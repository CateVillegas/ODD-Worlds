"""El grafo de LangGraph que conecta todo.

    python -m odd_worlds.agent.graph "que tipos de exoplanetas existen"
    python -m odd_worlds.agent.graph "buscame planetas rocosos con temperaturas extremas"
    python -m odd_worlds.agent.graph "contame mas del primero"

El modelo interpreta y redacta; el grafo controla el flujo.
Todo el control de flujo es código testeable sin llamar a ningún modelo.
"""

from __future__ import annotations

import os
import sys
from typing import Annotated, Literal, TypedDict

import pandas as pd
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field

from odd_worlds.catalog.anomaly import FEATURES, _fmt_ecc, analyze
from odd_worlds.catalog import fetch as catalog
from odd_worlds.kb.search import search as kb_search
from odd_worlds.agent import llm
from odd_worlds.agent.prompts import (
    ROUTER, EXPLAIN, REPORT, FILTERS, FOLLOWUP, EXPLORE_QUERY, EXPLORE,
)
from odd_worlds.catalog.explore import ExploreSpec, explore as explore_catalog
from odd_worlds.catalog.filters import (
    DISCOVERY_METHODS, NUMERIC, FilterSpec, apply_filters, describe, relax_step, relaxable,
)


MAX_RELAX_ATTEMPTS = 3
# Por debajo de 100 planetas el orden general se mantiene, pero el tope del
# ranking (lo que ve el usuario) cambia mucho entre submuestras: con 50, la
# mediana del top 10% compartido con un modelo entrenado sobre toda la
# población es 0.6; con 100, 0.8. Ver reports/min_subset.md.
MIN_SUBSET = 100

# Cuántos sospechosos se muestran aparte (los más raros entre ellos).
MAX_SUSPECTS = 10


# ── estado del grafo ─────────────────────────────────────────

# Cuántos turnos recuerda una conversación. Cada turno guardado viaja en cada
# llamada al modelo: más memoria es más costo por pregunta. Seis alcanzan
# para "de esos", "el segundo" y "no entendí lo anterior".
HISTORY_TURNS = 6
# Cuánto de cada respuesta se recuerda: lo que hace falta para saber de qué
# se habló, no el texto entero (los datos están en el estado).
HISTORY_CHARS = 400


def _keep_recent(old: list | None, new: list | None) -> list:
    """Reducer de LangGraph: suma los turnos nuevos y descarta los viejos."""
    return ((old or []) + (new or []))[-HISTORY_TURNS:]


class State(TypedDict, total=False):
    """Todo lo que entra acá se persiste en el checkpointer (msgpack), así
    que solo valores serializables: nada de DataFrames. El subconjunto se
    recalcula desde los filtros cuando hace falta (es determinista y barato)
    y de los resultados se guarda solo el top que se muestra.
    """
    question: str
    intent: str
    confidence: float
    filters: dict
    subset_size: int
    attempts: int
    relaxed: list[str]
    results: list[dict]
    suspects: list[dict]
    n_suspects: int  # todos los apartados; suspects guarda solo los más raros
    comparable: dict
    recommendations: list[dict]
    filters_failed: bool
    kb_hits: str
    kb_sources: list[str]
    # Exploración: la consulta (filtros, orden, límite, total) y la lista.
    explore: dict
    listing: list[dict]
    # "analysis" o "explore": de qué habla un seguimiento.
    last_kind: str
    # Lo que se habló: [{"q": pregunta, "a": respuesta resumida}]. Con reducer:
    # cada turno suma uno y el checkpointer lo conserva entre mensajes.
    history: Annotated[list[dict], _keep_recent]
    answer: str
    trace: list[str]


# Cuántos resultados se guardan en el estado (para el informe y los followups).
TOP_N = 20


# ── helpers ──────────────────────────────────────────────────

def _call_llm(prompt: str) -> str:
    return llm.call_text(prompt)


def _format_kb_hits(hits: pd.DataFrame) -> str:
    """Fragmentos de la KB delimitados y etiquetados como contenido externo.

    El delimitador le marca al modelo dónde empieza y termina lo que es dato.
    Si un texto descargado trae el cierre del delimitador (intento de
    "salirse" del bloque e inyectar instrucciones), se neutraliza.
    """
    parts = []
    for _, row in hits.iterrows():
        text = str(row["text"]).replace("</fragmento_externo", "&lt;/fragmento_externo")
        parts.append(
            f'<fragmento_externo fuente="{row["source"]}" seccion="{row["section"]}">\n'
            f"{text}\n</fragmento_externo>"
        )
    return "\n\n".join(parts)


def _sources(hits: pd.DataFrame) -> list[str]:
    """Las fuentes las pone el código, no el LLM: así no se inventan ni se
    pierden. 'local' es rareza.md, el documento propio del proyecto."""
    out = []
    for url in hits["url"]:
        name = "data/kb/raw/rareza.md (documento propio)" if url == "local" else url
        if name not in out:
            out.append(name)
    return out


def _brief(text: str, limit: int = HISTORY_CHARS) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def _history(state: State) -> str:
    """La conversación previa para los prompts. Vacía en el primer turno,
    así un turno suelto no carga texto de más."""
    turns = state.get("history") or []
    if not turns:
        return ""
    lines = "\n\n".join(f"Usuario: {t['q']}\nORBIT: {t['a']}" for t in turns)
    return f"Conversación hasta ahora (lo más reciente al final):\n{lines}\n\n"


def remembered(fn):
    """Envuelve un nodo: si devuelve una respuesta, la anota en la historia.
    Así ningún camino del grafo se olvida de recordar, ni los de plantilla."""
    def node(state: State) -> State:
        out = fn(state)
        if out.get("answer") and state.get("question"):
            out = {**out, "history": [{"q": state["question"], "a": _brief(out["answer"])}]}
        return out
    node.__name__ = fn.__name__
    node.__doc__ = fn.__doc__
    return node


def _reference(question: str, k: int = 3) -> str:
    """Material de la KB para que una lectura de datos pueda explicar (qué
    es una enana marrón, por qué importa el TSM) sin sacarlo de la memoria
    del modelo. La búsqueda es local y no gasta llamadas. Si la KB no está
    construida, la lectura sale igual, sin material: no es motivo para que
    falle un análisis que ya está hecho."""
    try:
        hits = kb_search(question, k=k)
    except Exception:  # índice ausente o roto: se sigue sin contexto
        return "(sin material de referencia)"
    return _format_kb_hits(hits) if len(hits) else "(sin material de referencia)"


def _step(state: State, msg: str) -> list[str]:
    """Traza nueva con un paso más. No se muta la lista del estado: los
    nodos de LangGraph deben devolver updates, no modificar su entrada.
    """
    return state.get("trace", []) + [msg]


JWST_COLS = ["pl_nobs_jwst_tran", "pl_nobs_jwst_e", "pl_nobs_jwst_di", "pl_nobs_jwst_pc"]


def _to_records(df: pd.DataFrame, n: int = TOP_N) -> list[dict]:
    """Top n como lista de dicts con tipos nativos (serializable)."""
    df = df.head(n).copy()
    # Observaciones del JWST ya aprobadas, de cualquier tipo (tránsito,
    # eclipse, imagen directa, curva de fase).
    present = [c for c in JWST_COLS if c in df.columns]
    df["jwst_obs"] = df[present].fillna(0).sum(axis=1).astype(int) if present else 0
    # Precisión de la masa: decide si el planeta está listo para proponerlo
    # (ver observability). Solo tiene sentido si la masa se midió.
    if "pl_bmasseerr1" in df.columns:
        err = (df["pl_bmasseerr1"].abs() + df["pl_bmasseerr2"].abs()) / 2
        df["mass_rel_err"] = (err / df["pl_bmasse"]).where(df.get("mass_source", "medida") == "medida")
    # Los z por variable viajan con cada resultado: la interfaz los usa para
    # mostrar en qué es raro el planeta y hacia qué lado.
    cols = ["pl_name", "hostname", "discoverymethod", "disc_year",
            "anomaly_score", "compared_on", "anomaly_type", "quality_status", "quality_flag",
            "mass_source", "mass_rel_err", "tags", *FEATURES,
            *[f"z_{f}" for f in FEATURES], "pl_orbeccen", "pl_tsm", "pl_esm", "sy_kmag", "jwst_obs",
            # la estrella: la ficha dibuja el tránsito a escala (radio del
            # planeta sobre radio de la estrella) y con el color de su temperatura
            "st_rad", "st_teff"]
    cols = [c for c in cols if c in df.columns]
    out = df[cols].astype(object).where(df[cols].notna(), None)
    return out.to_dict(orient="records")


def _fmt(v, digits: int = 1) -> str:
    return "s/d" if v is None or pd.isna(v) else f"{v:.{digits}f}"


def _format_recommendations(recs: list[dict]) -> str:
    if not recs:
        return ("Ninguno del top cumple las tres condiciones (no sospechoso, con TSM, "
                "sin observaciones JWST aprobadas).")
    return "\n".join(
        f"{i}. {r['pl_name']} — TSM={_fmt(r['pl_tsm'])} (percentil {r['tsm_percentile']:.0f} del catálogo), "
        f"estado: {r['quality_status']}, "
        + ("masa medida: listo para proponer" if r.get("mass_ready")
           else "falta medir la masa con precisión (<50%) antes de proponerlo")
        for i, r in enumerate(recs, 1)
    )


def _format_drivers(row: dict) -> str:
    """Las dos variables que más empujan, con signo: '+' es por encima de la mediana."""
    z = {f: row[f"z_{f}"] for f in FEATURES if row.get(f"z_{f}") is not None}
    top = sorted(z, key=lambda f: abs(z[f]), reverse=True)[:2]
    return ", ".join(f"{f} z={z[f]:+.1f}" for f in top)


def _format_suspects(suspects: list[dict]) -> str:
    if not suspects:
        return "Ninguno."
    return "\n".join(f"{i}. {r['pl_name']} — {r['quality_flag']} (score={r['anomaly_score']:.3f})"
                     for i, r in enumerate(suspects, 1))


LENS_TEXT = {"sin_masa": "sin masa ni densidad (masa calculada por el archivo)",
             "sin_radio": "sin radio ni densidad (radio calculado por el archivo)"}


def _format_scored(results: list[dict], top_n: int = 10) -> str:
    """Formatea los resultados del scoring para el prompt de reporte."""
    lines = []
    for i, row in enumerate(results[:top_n], 1):
        status = row.get("quality_status", "ok")
        flag = f" [{status}: {row['quality_flag']}]" if status != "ok" else " [ok]"
        drivers = _format_drivers(row) or row["anomaly_type"]
        lens = row.get("compared_on") or "completo"
        lens_note = "" if lens == "completo" else f", comparado {LENS_TEXT.get(lens, lens)}"
        tags = row.get("tags") or []
        lens_note += f", etiquetas: {'; '.join(tags)}" if tags else ""
        lines.append(
            f"{i}. {row['pl_name']} — percentil de rareza={100 * row['anomaly_score']:.1f}{lens_note}, "
            f"tipo={row['anomaly_type']}, variables: {drivers}{flag}\n"
            f"   P={row['pl_orbper']:.1f}d R={row['pl_rade']:.1f}Re "
            f"M={row['pl_bmasse']:.1f}Me ρ={row['pl_dens']:.2f} "
            f"Teq={row['pl_eqt']:.0f}K e={_fmt_ecc(row.get('pl_orbeccen'))}\n"
            f"   TSM={_fmt(row.get('pl_tsm'))} ESM={_fmt(row.get('pl_esm'))} "
            f"observaciones JWST aprobadas={row.get('jwst_obs', 0)}"
        )
    return "\n".join(lines)


# ── rareza frente al catálogo completo ───────────────────────

# Desde este percentil un planeta se marca como raro en una exploración. Es
# el mismo corte que usa la portada (frontend/lib/counts.mjs): un planeta no
# puede ser raro en una pantalla y no en otra.
RARE_PERCENTILE = 0.98

_GLOBAL: list = []  # [(catálogo del que salió, rareza por nombre)]


def global_scores() -> pd.DataFrame:
    """Rareza, calidad y atribución de cada planeta frente a todo el catálogo.

    Una exploración ("los más fríos") no arma un grupo para comparar: para
    decir si un planeta de la lista es raro se usa su rareza frente al
    catálogo entero, la misma que muestra la portada. Se calcula una vez por
    catálogo cargado (Isolation Forest sobre ~5.700 planetas tarda segundos)
    y se guarda junto al objeto del que salió, para no servir la de otro
    catálogo (en los tests se cambia por uno sintético).
    """
    full = catalog.load_catalog()
    if _GLOBAL and _GLOBAL[0][0] is full:
        return _GLOBAL[0][1]
    scored = analyze(catalog.complete_catalog())
    added = [c for c in scored.columns if c not in full.columns]
    out = scored.drop_duplicates("pl_name").set_index("pl_name")[added]
    _GLOBAL[:] = [(full, out)]
    return out


# ── nodos ────────────────────────────────────────────────────

Intent = Literal["greeting", "knowledge", "analysis", "explore", "followup", "off_topic", "ask_user"]


class RouterOutput(BaseModel):
    intent: Intent
    confidence: float = Field(ge=0, le=1)


# Por debajo de esto se repregunta. Es una heurística, no un número
# calibrado: la "confianza" que reporta un LLM sobre sí mismo no es una
# probabilidad. Sirve para que el modelo tenga una salida explícita cuando
# duda, y para que esa salida la decida el código y no el prompt.
ROUTER_MIN_CONFIDENCE = 0.5


def route(state: State) -> State:
    """Clasifica la intención del usuario con el LLM (salida estructurada).

    Si el LLM falla o devuelve algo inválido se repregunta. Antes se
    defaulteaba a knowledge buscando palabras en el texto: eso responde con
    seguridad a una pregunta que nadie entendió.
    """
    try:
        out = llm.call_structured(ROUTER.format(question=state["question"], history=_history(state)),
                                  RouterOutput)
        intent, confidence = out.intent, out.confidence
    except llm.LLMError:
        intent, confidence = "ask_user", 0.0

    return {"intent": intent, "confidence": confidence,
            "trace": _step(state, f"route → {intent} (conf={confidence:.2f})")}


def node_kb_search(state: State) -> State:
    """Busca en la base de conocimiento."""
    hits = kb_search(state["question"], k=5)
    kb_text = _format_kb_hits(hits)

    return {"kb_hits": kb_text, "kb_sources": _sources(hits),
            "trace": _step(state, f"kb_search → {len(hits)} fragmentos")}


def explain(state: State) -> State:
    """Redacta una respuesta de conocimiento con el LLM."""
    prompt = EXPLAIN.format(
        question=state["question"],
        history=_history(state),
        kb_hits=state.get("kb_hits", "(sin fragmentos)"),
    )
    try:
        answer, step = _call_llm(prompt), "explain → respuesta generada"
    except llm.LLMError:
        answer = ("No pude redactar la explicación ahora (falló el modelo de lenguaje). "
                  "Probá de nuevo en un momento; mientras tanto, estas son las fuentes "
                  "donde está la respuesta.")
        step = "explain → falló el LLM"
    sources = state.get("kb_sources", [])
    if sources:
        answer += "\n\nFuentes:\n" + "\n".join(f"- {s}" for s in sources)

    return {"answer": answer, "trace": _step(state, step)}


def parse_filters(state: State) -> State:
    """Traduce la pregunta del usuario a filtros sobre el catálogo.

    Le pide al LLM que devuelva un JSON con los filtros. Si no puede
    parsear la respuesta, deja filtros vacíos (se analiza todo).
    """
    prompt = FILTERS.format(
        question=state["question"],
        history=_history(state),
        methods=", ".join(DISCOVERY_METHODS),
        columns="\n".join(f"- {c}: {d}" for c, d in NUMERIC.items()),
    )
    try:
        spec = llm.call_structured(prompt, FilterSpec)
    except llm.LLMError:
        # No se interpreta "no entendí" como "sin filtros": eso analizaría
        # el catálogo entero como si el usuario lo hubiera pedido.
        return {"filters_failed": True,
                "trace": _step(state, "parse_filters → no se pudo interpretar")}
    filters = [c.model_dump() for c in spec.conditions]

    return {
        "filters": filters,
        "filters_failed": False,
        "attempts": 0,
        "relaxed": [],
        "results": [],
        "suspects": [],
        "recommendations": [],
        "last_kind": "analysis",
        "trace": _step(state, f"parse_filters → {describe(filters)}"),
    }


def query(state: State) -> State:
    """Filtra el catálogo según los filtros parseados."""
    df = catalog.complete_catalog()
    total = len(df)

    df = apply_filters(df, state.get("filters", []))
    return {"subset_size": len(df),
            "trace": _step(state, f"query → {len(df)} planetas (de {total} completos)")}


def relax(state: State) -> State:
    """Afloja un escalón el filtro que hoy limita (ver filters.relax_step)."""
    attempts = state.get("attempts", 0) + 1
    filters, note = relax_step(catalog.complete_catalog(), state.get("filters", []))
    relaxed = list(state.get("relaxed", [])) + ([note] if note else [])
    return {
        "filters": filters,
        "attempts": attempts,
        "relaxed": relaxed,
        "trace": _step(state, f"relax → intento {attempts}: {note or 'nada que aflojar'}"),
    }


def score(state: State) -> State:
    """Corre Isolation Forest y atribución sobre el subconjunto."""
    full = catalog.complete_catalog()
    df = apply_filters(full, state.get("filters", []))
    # La rareza se mide dentro de la pregunta; la calidad, contra el catálogo.
    # Cada planeta se compara solo en lo que se midió (anomaly.LENSES); el
    # que no tiene al menos MIN_SUBSET comparables no se puntúa.
    scored = analyze(df, reference=full, min_comparables=MIN_SUBSET)
    comparable = {k: int(v) for k, v in scored["compared_on"].value_counts().items()}
    comparable["sin_comparables"] = int(scored["anomaly_score"].isna().sum())
    scored = scored[scored["anomaly_score"].notna()]
    if scored.empty:
        return {"results": [], "suspects": [], "n_suspects": 0, "comparable": comparable,
                "trace": _step(state, "score → ningún grupo de 100 comparables")}

    # Un dato roto (densidad imposible, error enorme) es lo más "raro" que
    # hay: compartiendo ranking ocupaba los primeros lugares (16 de 20 entre
    # los rocosos, reports/quality_by_query.md). Van en una lista aparte,
    # con su motivo: se muestran, no se esconden.
    bad = scored["quality_status"] == "sospechoso"
    clean, suspects = scored[~bad], scored[bad]
    n_flagged = (clean.head(10)["quality_status"] != "ok").sum()
    n_combo = (clean.head(10)["anomaly_type"] == "combinación").sum()
    return {"results": _to_records(clean),
            "suspects": _to_records(suspects, MAX_SUSPECTS),
            "n_suspects": len(suspects),
            "comparable": comparable,
            "trace": _step(state, f"score → top 10: {n_flagged} no-ok, {n_combo} combinación; "
                                  f"{len(suspects)} sospechosos aparte; comparados: {comparable}")}


# Cuántos candidatos a observar se recomiendan.
MAX_RECOMMENDATIONS = 5

# Batalha et al. 2019 (ApJL 885, L25): con la masa conocida a peor que ~50%,
# la incertidumbre de la masa domina lo que se puede inferir de la atmósfera
# (~20% para un análisis detallado). Es el criterio para "listo para proponer";
# por debajo, el siguiente paso es medir la masa, no pedir el JWST.
MASS_PRECISION_READY = 0.5


def _mass_ready(r: dict) -> bool:
    err = r.get("mass_rel_err")
    return r.get("mass_source", "medida") == "medida" and err is not None and err <= MASS_PRECISION_READY


def observability(state: State) -> State:
    """Raro no alcanza: tiene que poder mirarse y no estar ya mirado.

    De los resultados más raros se recomiendan los que:
      - no son sospechosos (un dato roto no merece tiempo de telescopio),
      - no tienen observaciones del JWST ya aprobadas,
      - tienen TSM (Kempton+2018), que es la métrica con la que la
        comunidad prioriza objetivos para espectroscopía de transmisión.
    Primero los que tienen la masa medida (MASS_PRECISION_READY), después
    los que necesitan medirla; dentro de cada grupo, por TSM. No se usan umbrales propios de "observable": se
    informa el percentil de TSM dentro del catálogo y el informe lo dice.
    """
    tsm_all = catalog.complete_catalog()["pl_tsm"].dropna().to_numpy()
    recs = []
    for r in state.get("results", []):
        if r.get("quality_status") == "sospechoso" or r.get("jwst_obs", 0) > 0 or r.get("pl_tsm") is None:
            continue
        pct = 100 * float((tsm_all <= r["pl_tsm"]).mean()) if len(tsm_all) else 0.0
        recs.append({"pl_name": r["pl_name"], "pl_tsm": r["pl_tsm"], "tsm_percentile": pct,
                     "quality_status": r.get("quality_status", "ok"),
                     "mass_ready": _mass_ready(r), "mass_rel_err": r.get("mass_rel_err")})
    # Primero los listos para proponer; dentro de cada grupo, por TSM.
    recs = sorted(recs, key=lambda r: (r["mass_ready"], r["pl_tsm"]), reverse=True)[:MAX_RECOMMENDATIONS]
    observed = sum(r.get("jwst_obs", 0) > 0 for r in state.get("results", []))
    return {"recommendations": recs,
            "trace": _step(state, f"observability → {len(recs)} recomendados, "
                                  f"{observed} del top ya con JWST")}


def report(state: State) -> State:
    """Redacta el informe de análisis con el LLM."""
    scored = state["results"]
    total_df = catalog.load_catalog()
    relaxed = state.get("relaxed", [])
    relaxed_note = ""
    if relaxed:
        relaxed_note = "- Se aflojaron filtros: " + "; ".join(relaxed)

    filters_str = describe(state.get("filters", []))

    prompt = REPORT.format(
        question=state["question"],
        subset_size=state["subset_size"],
        total_size=len(total_df),
        complete_size=len(catalog.complete_catalog()),
        filters=filters_str,
        relaxed_note=relaxed_note,
        scored=_format_scored(scored),
        suspects=_format_suspects(state.get("suspects", [])),
        recommendations=_format_recommendations(state.get("recommendations", [])),
        observed_top=sum((r.get("jwst_obs") or 0) > 0 for r in scored[:10]),
        n_suspects=state.get("n_suspects", len(state.get("suspects", []))),
        kb_hits=_reference(state["question"]),
        history=_history(state),
    )
    try:
        answer, step = _call_llm(prompt), "report → respuesta generada"
    except llm.LLMError:
        # Los números ya están calculados: si falla la redacción, se muestran
        # tal cual en vez de dejar al usuario sin resultado.
        answer = (
            f"No pude redactar el informe (falló el modelo de lenguaje), pero el análisis "
            f"está hecho. Analicé {state['subset_size']} planetas con filtros: {filters_str}.\n\n"
            f"Los más raros:\n{_format_scored(scored, top_n=5)}\n\n"
            f"Recomendados para observar:\n"
            f"{_format_recommendations(state.get('recommendations', []))}\n\n"
            f"Sospechosos apartados (probables errores de dato):\n"
            f"{_format_suspects(state.get('suspects', []))}"
        )
        step = "report → plantilla (falló el LLM)"

    return {"answer": answer, "trace": _step(state, step)}


# ── explorar ─────────────────────────────────────────────────

# Cómo se nombra y en qué unidad va cada columna en el texto para el modelo.
COL_TEXT = {
    "pl_orbper": ("período", "días"), "pl_rade": ("radio", "R⊕"), "pl_bmasse": ("masa", "M⊕"),
    "pl_dens": ("densidad", "g/cm³"), "pl_eqt": ("temperatura de equilibrio", "K"),
    "pl_orbeccen": ("excentricidad", ""), "st_teff": ("temperatura de la estrella", "K"),
    "pl_tsm": ("TSM", ""), "pl_esm": ("ESM", ""), "sy_kmag": ("brillo de la estrella (K)", "mag"),
    "disc_year": ("año de descubrimiento", ""),
}


# El método de descubrimiento explica muchas rarezas de una lista: los
# gigantes fotografiados lejos de su estrella tienen temperaturas de
# equilibrio de pocos kelvin, y eso no quiere decir que estén helados.
METHOD_ES = {
    "Transit": "tránsito", "Radial Velocity": "velocidad radial", "Microlensing": "microlente",
    "Imaging": "imagen directa", "Transit Timing Variations": "variaciones en el tiempo de tránsito",
    "Eclipse Timing Variations": "variaciones en el tiempo de eclipse",
    "Orbital Brightness Modulation": "modulación de brillo orbital", "Pulsar Timing": "cronometraje de púlsar",
    "Astrometry": "astrometría",
}


def _val(col: str, v) -> str:
    if v is None or pd.isna(v):
        return "s/d"
    unit = COL_TEXT.get(col, (col, ""))[1]
    num = f"{v:.0f}" if col in ("pl_eqt", "st_teff", "disc_year") else f"{v:.3g}"
    return f"{num} {unit}".strip()


def _format_listing(rows: list[dict], sort_by: str | None) -> str:
    """Una línea por planeta con lo que hace falta para leer la lista: el
    valor por el que se ordenó, unas medidas de contexto y las tres marcas
    del producto (raro, dato dudoso, ya mirado por el JWST)."""
    shown = list(dict.fromkeys(([sort_by] if sort_by else []) + ["pl_rade", "pl_bmasse", "pl_eqt"]))
    lines = []
    for i, r in enumerate(rows, 1):
        vals = "; ".join(f"{COL_TEXT[c][0]} {_val(c, r.get(c))}" for c in shown)
        score = r.get("anomaly_score")
        if r.get("quality_status") == "sospechoso":
            rare = f"dato dudoso: {r.get('quality_flag')}"
        elif score is None:
            rare = "sin rareza calculada (le faltan medidas para compararlo)"
        else:
            # Dicho sin ambigüedad: con "percentil 97" a secas, el modelo lo
            # llamaba raro aunque la interfaz (corte en 98) mostrara que no.
            pct = f"percentil {100 * score:.0f} del catálogo"
            rare = (f"es raro ({pct})" if score >= RARE_PERCENTILE
                    else f"no es raro ({pct}; raro es desde el percentil {100 * RARE_PERCENTILE:.0f})")
        jwst = (f"JWST: {r['jwst_obs']} observaciones aprobadas" if r.get("jwst_obs")
                else "JWST: sin observaciones aprobadas")
        method = METHOD_ES.get(r.get("discoverymethod"), r.get("discoverymethod") or "método desconocido")
        lines.append(f"{i}. {r['pl_name']} — {vals}; descubierto por {method}; {rare}; {jwst}")
    return "\n".join(lines)


def _order_text(q: dict) -> str:
    if not q.get("sort_by"):
        return "sin orden (búsqueda o conteo)"
    label = COL_TEXT.get(q["sort_by"], (q["sort_by"], ""))[0]
    return f"{label}, de {'mayor a menor' if q.get('descending', True) else 'menor a mayor'}"


def parse_query(state: State) -> State:
    """Traduce una pregunta de exploración a filtros, orden y cantidad."""
    prompt = EXPLORE_QUERY.format(
        question=state["question"],
        history=_history(state),
        methods=", ".join(DISCOVERY_METHODS),
        columns="\n".join(f"- {c}: {d}" for c, d in NUMERIC.items()),
    )
    try:
        spec = llm.call_structured(prompt, ExploreSpec)
    except llm.LLMError:
        return {"filters_failed": True, "trace": _step(state, "parse_query → no se pudo interpretar")}
    q = {"conditions": [c.model_dump() for c in spec.conditions], "sort_by": spec.sort_by,
         "descending": spec.descending, "limit": spec.limit}
    return {"explore": q, "filters_failed": False,
            "trace": _step(state, f"parse_query → {describe(q['conditions'])}; orden: {_order_text(q)}")}


def explore(state: State) -> State:
    """Filtra y ordena el catálogo entero, no solo los planetas completos:
    "el más frío" puede no tener la masa medida y sigue siendo el más frío.
    Cada fila trae su rareza frente al catálogo, si se pudo calcular."""
    q = state["explore"]
    top, total = explore_catalog(catalog.load_catalog(), q["conditions"], q["sort_by"],
                                 q["descending"], q["limit"])
    merged = top.join(global_scores(), on="pl_name")
    rows = _to_records(merged, n=len(merged))
    return {"explore": {**q, "total": total}, "listing": rows, "last_kind": "explore",
            "trace": _step(state, f"explore → {total} cumplen, se muestran {len(rows)}")}


def _explore_query(question: str, q: dict) -> str:
    """Qué buscar en la KB para leer una lista: la pregunta más el nombre y
    el código de la columna ordenada. Así entra su definición (la KB tiene un
    fragmento por columna) y ORBIT puede decir qué mide de verdad."""
    col = q.get("sort_by")
    return f"{question} {COL_TEXT[col][0]} {col}" if col in COL_TEXT else question


def explore_report(state: State) -> State:
    """Redacta la lectura de la lista con el LLM."""
    q, rows = state["explore"], state.get("listing", [])
    listing = _format_listing(rows, q.get("sort_by"))
    prompt = EXPLORE.format(question=state["question"], filters=describe(q["conditions"]),
                            order=_order_text(q), total=q["total"], shown=len(rows), listing=listing,
                            kb_hits=_reference(_explore_query(state["question"], q)),
                            history=_history(state))
    try:
        answer, step = _call_llm(prompt), "explore_report → respuesta generada"
    except llm.LLMError:
        answer = (f"No pude redactar la respuesta (falló el modelo de lenguaje), pero la búsqueda "
                  f"está hecha: {q['total']} planetas cumplen. Los primeros:\n\n{listing}")
        step = "explore_report → plantilla (falló el LLM)"
    return {"answer": answer, "trace": _step(state, step)}


def no_matches(state: State) -> State:
    """Nadie cumple la búsqueda. Plantilla: no hay nada que redactar."""
    q = state["explore"]
    return {"answer": (f"Ningún planeta del catálogo cumple esa búsqueda ({describe(q['conditions'])}). "
                       "Probá con un rango más amplio o con una condición menos."),
            "trace": _step(state, "no_matches → 0 planetas")}


def followup(state: State) -> State:
    """Responde sobre resultados que ya están en el estado."""
    if state.get("last_kind") == "explore" and state.get("listing"):
        q = state["explore"]
        context = (f"Última búsqueda: {describe(q['conditions'])}; orden: {_order_text(q)}; "
                   f"{q.get('total')} cumplen.\n" + _format_listing(state["listing"], q.get("sort_by")))
        try:
            answer = _call_llm(FOLLOWUP.format(results=context, question=state["question"],
                                               history=_history(state)))
        except llm.LLMError:
            answer = ("No pude redactar la respuesta ahora (falló el modelo de lenguaje). "
                      "Esta es la última búsqueda:\n\n" + context)
        return {"answer": answer, "trace": _step(state, "followup → respuesta sobre la última búsqueda")}

    scored = state.get("results")
    if not scored:
        return {
            "answer": "Todavía no hice ningún análisis en esta conversación. "
                      "¿Querés que busque algo?",
            "trace": _step(state, "followup → sin datos previos"),
        }

    context = (_format_scored(scored) + "\n\nSospechosos apartados (probables errores de dato):\n"
               + _format_suspects(state.get("suspects", [])))
    prompt = FOLLOWUP.format(results=context, question=state["question"], history=_history(state))
    try:
        answer = _call_llm(prompt)
    except llm.LLMError:
        answer = ("No pude redactar la respuesta ahora (falló el modelo de lenguaje). "
                  "Estos son los resultados del análisis anterior:\n\n" + context)

    return {"answer": answer, "trace": _step(state, "followup → respuesta sobre datos previos")}


def _count(n: int) -> str:
    """Formato argentino: 6.488, no 6,488."""
    return f"{n:,}".replace(",", ".")


def greeting(state: State) -> State:
    """Saludo y "qué puedo preguntar". Plantilla: no hay nada que redactar,
    y así cuesta una sola llamada (la del router). El tamaño del catálogo
    sale del catálogo cargado, no de un número escrito a mano."""
    n = _count(len(catalog.load_catalog()))
    return {
        "answer": (
            f"Hola, soy ORBIT. Conozco los {n} exoplanetas confirmados del catálogo de la NASA "
            "y te ayudo a recorrerlo: buscar, ordenar y comparar planetas, encontrar los que no "
            "se parecen a ningún otro y decidir cuáles vale la pena observar.\n\n"
            "Podés pedirme cosas como:\n"
            "- ¿Cuáles son los planetas más fríos?\n"
            "- ¿Qué planetas rocosos son raros y se podrían observar?\n"
            "- ¿Qué es el TSM y para qué sirve?\n\n"
            "Y si algo de lo que te muestro no se entiende, preguntámelo."
        ),
        "trace": _step(state, "greeting → bienvenida"),
    }


def off_topic(state: State) -> State:
    """Fuera del dominio. Plantilla y no redacción: si el modelo escribe la
    negativa, puede terminar contestando "solo un poquito" la pregunta."""
    return {
        "answer": ("Eso queda fuera de lo que sé hacer: solo hablo de exoplanetas, del catálogo de la "
                   "NASA y de lo que calculo con él (la rareza, el TSM, las observaciones del JWST). "
                   "¿Querés que busquemos algo ahí? Por ejemplo: «¿cuáles son los planetas más "
                   "calientes?»"),
        "trace": _step(state, "off_topic → fuera del dominio"),
    }


FILTERS_FAILED_MSG = (
    "No pude traducir tu pregunta a filtros sobre el catálogo. "
    "Probá nombrando una característica concreta: por ejemplo "
    "\"planetas gigantes con órbitas muy excéntricas\" o "
    "\"planetas rocosos alrededor de estrellas frías\"."
)


def insufficient(state: State) -> State:
    """Respuesta de datos insuficientes. Plantilla, sin LLM: los números
    salen del estado y no hay nada que redactar que justifique una llamada.
    """
    n, total = state.get("subset_size", 0), len(catalog.complete_catalog())
    relaxed = state.get("relaxed", [])
    if n >= MIN_SUBSET:
        # Alcanzaban en total, pero no comparables entre sí: a unos les falta
        # la masa medida y a otros el radio.
        first = (f"Con esos filtros quedan {n} planetas, pero no hay {MIN_SUBSET} comparables "
                 f"en las mismas variables medidas (a unos el archivo les calculó la masa y a "
                 f"otros el radio), así que no los puntué.")
    else:
        first = (f"Con esos filtros quedan {n} planetas (de {total} con las variables del modelo "
                 f"completas). Con menos de {MIN_SUBSET} comparables el score de rareza no es "
                 f"confiable, así que no los puntué.")
    lines = [first, f"Filtros finales: {describe(state.get('filters', []))}."]
    if relaxed:
        lines.append("Intenté aflojar: " + "; ".join(relaxed) + ".")
    lines.append("Probá con una condición menos o con rangos más amplios.")
    return {"answer": "\n\n".join(lines),
            "trace": _step(state, f"insufficient → {n} < {MIN_SUBSET}, no se puntúa")}


def cant_filter(state: State) -> State:
    """El pedido era un análisis pero los filtros no se pudieron interpretar."""
    return {"answer": FILTERS_FAILED_MSG,
            "trace": _step(state, "cant_filter → pide reformular")}


def ask_user(state: State) -> State:
    """No se entendió la pregunta, pide que reformule."""
    return {
        "answer": "No estoy seguro de qué querés hacer. ¿Podrías reformular la pregunta? "
                  "Puedo explicarte sobre tipos de exoplanetas, buscar planetas raros "
                  "en el catálogo, o contarte más sobre un resultado anterior.",
        "trace": _step(state, "ask_user → repreguntando"),
    }


# ── decisiones de ruteo (deterministas) ──────────────────────

def after_route(state: State) -> str:
    """Decide qué nodo sigue según la intención clasificada."""
    intent = state.get("intent", "ask_user")
    if state.get("confidence", 0) < ROUTER_MIN_CONFIDENCE:
        return "ask_user"
    if intent == "greeting":
        return "greeting"
    elif intent == "knowledge":
        return "kb_search"
    elif intent == "analysis":
        return "parse_filters"
    elif intent == "explore":
        return "parse_query"
    elif intent == "followup":
        return "followup"
    elif intent == "off_topic":
        return "off_topic"
    else:
        return "ask_user"


def after_parse(state: State) -> str:
    return "cant_filter" if state.get("filters_failed") else "query"


def after_parse_query(state: State) -> str:
    return "cant_filter" if state.get("filters_failed") else "explore"


def after_explore(state: State) -> str:
    return "explore_report" if state.get("listing") else "no_matches"


def after_query(state: State) -> str:
    """El ciclo: si hay pocos planetas y quedan intentos, relaja.
    Si se acabaron, no se puntúa: se avisa que no alcanzan los datos.
    """
    size = state.get("subset_size", 0)
    attempts = state.get("attempts", 0)
    if size >= MIN_SUBSET:
        return "score"
    if attempts < MAX_RELAX_ATTEMPTS and relaxable(state.get("filters", [])):
        return "relax"
    return "insufficient"


def after_score(state: State) -> str:
    """Puede haber 100 planetas y ningún grupo de 100 comparables."""
    return "observability" if state.get("results") or state.get("suspects") else "insufficient"


# ── construcción del grafo ───────────────────────────────────

def build_graph(checkpointer=None):
    g = StateGraph(State)

    # Todos los nodos pasan por remembered: el que responde, queda en la historia.
    g.add_node("route", remembered(route))
    g.add_node("greeting", remembered(greeting))
    g.add_node("off_topic", remembered(off_topic))
    g.add_node("kb_search", remembered(node_kb_search))
    g.add_node("explain", remembered(explain))
    g.add_node("parse_filters", remembered(parse_filters))
    g.add_node("query", remembered(query))
    g.add_node("relax", remembered(relax))
    g.add_node("score", remembered(score))
    g.add_node("observability", remembered(observability))
    g.add_node("report", remembered(report))
    g.add_node("followup", remembered(followup))
    g.add_node("parse_query", remembered(parse_query))
    g.add_node("explore", remembered(explore))
    g.add_node("explore_report", remembered(explore_report))
    g.add_node("no_matches", remembered(no_matches))
    g.add_node("ask_user", remembered(ask_user))
    g.add_node("cant_filter", remembered(cant_filter))
    g.add_node("insufficient", remembered(insufficient))

    g.set_entry_point("route")

    # Después del router: camino determinista según intent
    g.add_conditional_edges("route", after_route)

    # Camino de conocimiento: kb_search → explain → fin
    g.add_edge("kb_search", "explain")
    g.add_edge("explain", END)

    # Camino de análisis: parse_filters → query → (relax|score)
    g.add_conditional_edges("parse_filters", after_parse)
    g.add_conditional_edges("query", after_query)
    g.add_edge("relax", "query")  # el ciclo
    g.add_conditional_edges("score", after_score)
    g.add_edge("observability", "report")
    g.add_edge("report", END)

    # Caminos directos al final
    # explorar: traducir → consultar → redactar (o avisar que no hay nada)
    g.add_conditional_edges("parse_query", after_parse_query)
    g.add_conditional_edges("explore", after_explore)
    g.add_edge("explore_report", END)
    g.add_edge("no_matches", END)

    g.add_edge("greeting", END)
    g.add_edge("off_topic", END)
    g.add_edge("followup", END)
    g.add_edge("ask_user", END)
    g.add_edge("cant_filter", END)
    g.add_edge("insufficient", END)

    return g.compile(checkpointer=checkpointer)


def build_analysis_graph():
    """El tramo determinista del grafo, solo: consulta, ciclo de aflojar,
    score y observabilidad. Mismos nodos y mismas aristas condicionales que
    en build_graph; lo que falta es lo que necesita un LLM (route,
    parse_filters, report). Lo usa la interfaz cuando el usuario edita los
    filtros a mano: con los filtros explícitos no hay nada que interpretar.
    """
    g = StateGraph(State)
    for name, fn in [("query", query), ("relax", relax), ("score", score),
                     ("observability", observability), ("insufficient", insufficient)]:
        g.add_node(name, fn)
    g.set_entry_point("query")
    g.add_conditional_edges("query", after_query)
    g.add_edge("relax", "query")
    g.add_conditional_edges("score", after_score)
    g.add_edge("observability", END)
    g.add_edge("insufficient", END)
    return g.compile()


_analysis_graph = build_analysis_graph()

# Lo que un análisis deja en el estado de la conversación. /analyze lo
# escribe en el thread para que un seguimiento hable del análisis editado.
ANALYSIS_KEYS = ("filters", "subset_size", "attempts", "relaxed", "results",
                 "suspects", "n_suspects", "recommendations", "comparable", "last_kind")


def run_analysis(filters: list[dict]) -> State:
    """Análisis con filtros explícitos, sin LLM."""
    conditions = [c.model_dump() for c in FilterSpec(conditions=filters).conditions]
    initial: State = {"filters": conditions, "attempts": 0, "relaxed": [], "results": [],
                      "suspects": [], "recommendations": [], "last_kind": "analysis",
                      "answer": "", "trace": []}
    return _analysis_graph.invoke(initial)


# ── ejecución ────────────────────────────────────────────────

_graph = build_graph()


def run(question: str, thread_id: str | None = None,
        graph=None) -> dict:
    """Ejecuta el grafo con una pregunta.

    thread_id: identificador de conversación para el checkpointer.
    graph: grafo compilado con checkpointer (si no se pasa, usa el default sin persistencia).
    """
    g = graph or _graph
    initial: State = {"question": question, "trace": []}
    config = {"configurable": {"thread_id": thread_id}} if thread_id else None
    result = g.invoke(initial, config=config)
    return result


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    q = " ".join(sys.argv[1:]) or "que tipos de exoplanetas existen"
    print(f"pregunta: {q}\n")

    result = run(q)

    print("─" * 60)
    print(result.get("answer", "(sin respuesta)"))
    print("─" * 60)
    print("\ntraza:")
    for step in result.get("trace", []):
        print(f"  → {step}")
