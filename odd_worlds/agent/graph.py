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
from typing import Literal, TypedDict

import numpy as np
import pandas as pd
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field

from odd_worlds.catalog.anomaly import (
    FEATURES, LOG_COLS, Z_THRESHOLD,
    prepare_features, score_anomalies, attribute, top_two_drivers, flag_quality,
)
from odd_worlds.catalog import fetch as catalog
from odd_worlds.kb.search import search as kb_search
from odd_worlds.agent import llm
from odd_worlds.agent.prompts import ROUTER, EXPLAIN, REPORT, FILTERS, FOLLOWUP
from odd_worlds.catalog.filters import (
    DISCOVERY_METHODS, NUMERIC, FilterSpec, apply_filters, describe, relax_step, relaxable,
)


MAX_RELAX_ATTEMPTS = 3
MIN_SUBSET = 50


# ── estado del grafo ─────────────────────────────────────────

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
    filters_failed: bool
    kb_hits: str
    kb_sources: list[str]
    answer: str
    trace: list[str]


# Cuántos resultados se guardan en el estado (para el informe y los followups).
TOP_N = 20


# ── helpers ──────────────────────────────────────────────────

def _call_llm(prompt: str, max_tokens: int = 400) -> str:
    return llm.call_text(prompt, max_tokens)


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


def _step(state: State, msg: str) -> list[str]:
    """Traza nueva con un paso más. No se muta la lista del estado: los
    nodos de LangGraph deben devolver updates, no modificar su entrada.
    """
    return state.get("trace", []) + [msg]


def _to_records(df: pd.DataFrame) -> list[dict]:
    """Top N como lista de dicts con tipos nativos (serializable)."""
    cols = ["pl_name", "anomaly_score", "anomaly_type", "quality_flag", *FEATURES,
            "pl_tsm", "pl_esm"]
    cols = [c for c in cols if c in df.columns]
    out = df.head(TOP_N)[cols].astype(object).where(df.head(TOP_N)[cols].notna(), None)
    return out.to_dict(orient="records")


def _format_scored(results: list[dict], top_n: int = 10) -> str:
    """Formatea los resultados del scoring para el prompt de reporte."""
    lines = []
    for i, row in enumerate(results[:top_n], 1):
        flag = f" ⚠ {row['quality_flag']}" if row.get("quality_flag", "") else ""
        lines.append(
            f"{i}. {row['pl_name']} — score={row['anomaly_score']:.3f}, "
            f"drivers={row['anomaly_type']}{flag}\n"
            f"   P={row['pl_orbper']:.1f}d R={row['pl_rade']:.1f}Re "
            f"M={row['pl_bmasse']:.1f}Me ρ={row['pl_dens']:.2f} "
            f"Teq={row['pl_eqt']:.0f}K e={row['pl_orbeccen']:.2f}"
        )
    return "\n".join(lines)


# ── nodos ────────────────────────────────────────────────────

Intent = Literal["greeting", "knowledge", "analysis", "followup", "ask_user"]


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
        out = llm.call_structured(ROUTER.format(question=state["question"]),
                                  RouterOutput, max_tokens=200)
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
        kb_hits=state.get("kb_hits", "(sin fragmentos)"),
    )
    answer = _call_llm(prompt)
    sources = state.get("kb_sources", [])
    if sources:
        answer += "\n\nFuentes:\n" + "\n".join(f"- {s}" for s in sources)

    return {"answer": answer, "trace": _step(state, "explain → respuesta generada")}


def parse_filters(state: State) -> State:
    """Traduce la pregunta del usuario a filtros sobre el catálogo.

    Le pide al LLM que devuelva un JSON con los filtros. Si no puede
    parsear la respuesta, deja filtros vacíos (se analiza todo).
    """
    prompt = FILTERS.format(
        question=state["question"],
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
    df = apply_filters(catalog.complete_catalog(), state.get("filters", [])).copy()

    X = prepare_features(df)
    df["anomaly_score"] = score_anomalies(X)

    zscores = attribute(df)
    z_cols = zscores.columns.tolist()
    df = pd.concat([df, zscores], axis=1)
    df["anomaly_type"] = df.apply(lambda row: top_two_drivers(row, z_cols), axis=1)
    df["quality_flag"] = flag_quality(df)

    scored = df.sort_values("anomaly_score", ascending=False)

    n_flagged = (scored.head(10)["quality_flag"] != "").sum()
    n_combo = (scored.head(10)["anomaly_type"] == "combinación").sum()
    return {"results": _to_records(scored),
            "trace": _step(state, f"score → top 10: {n_flagged} flagged, {n_combo} combinación")}


def observability(state: State) -> State:
    """Agrega info de observabilidad al reporte.

    TSM y ESM ya están en el catálogo (no las calculamos nosotros).
    Por ahora las incluimos en el scored si están disponibles.
    """
    top = state.get("results", [])[:10]
    n_with_tsm = sum(r.get("pl_tsm") is not None for r in top)
    return {"trace": _step(state, f"observability → {n_with_tsm}/10 del top con TSM")}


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
    )
    answer = _call_llm(prompt)

    return {"answer": answer, "trace": _step(state, "report → respuesta generada")}


def followup(state: State) -> State:
    """Responde sobre resultados que ya están en el estado."""
    scored = state.get("results")
    if not scored:
        return {
            "answer": "Todavía no hice ningún análisis en esta conversación. "
                      "¿Querés que busque algo?",
            "trace": _step(state, "followup → sin datos previos"),
        }

    context = _format_scored(scored)
    prompt = FOLLOWUP.format(results=context, question=state["question"])
    answer = _call_llm(prompt)

    return {"answer": answer, "trace": _step(state, "followup → respuesta sobre datos previos")}


def greeting(state: State) -> State:
    """Responde a saludos y preguntas generales sobre el sistema."""
    return {
        "answer": (
            "¡Hola! Soy ORBIT, un sistema que analiza los más de "
            "6.000 exoplanetas confirmados del catálogo de la NASA y "
            "encuentra los más raros estadísticamente.\n\n"
            "Podés preguntarme lo que quieras sobre exoplanetas: cómo se "
            "detectan, qué tipos hay, cuáles están en la zona habitable... "
            "Y si querés, puedo buscar los más anómalos aplicando filtros "
            "que vos me digas.\n\n"
            "¿Qué te gustaría saber?"
        ),
        "trace": _step(state, "greeting → bienvenida"),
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
    lines = [
        f"Con esos filtros quedan {n} planetas (de {total} con datos completos). "
        f"Con menos de {MIN_SUBSET} el score de rareza no es confiable, así que no los puntué.",
        f"Filtros finales: {describe(state.get('filters', []))}.",
    ]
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
    elif intent == "followup":
        return "followup"
    else:
        return "ask_user"


def after_parse(state: State) -> str:
    return "cant_filter" if state.get("filters_failed") else "query"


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


# ── construcción del grafo ───────────────────────────────────

def build_graph(checkpointer=None):
    g = StateGraph(State)

    g.add_node("route", route)
    g.add_node("greeting", greeting)
    g.add_node("kb_search", node_kb_search)
    g.add_node("explain", explain)
    g.add_node("parse_filters", parse_filters)
    g.add_node("query", query)
    g.add_node("relax", relax)
    g.add_node("score", score)
    g.add_node("observability", observability)
    g.add_node("report", report)
    g.add_node("followup", followup)
    g.add_node("ask_user", ask_user)
    g.add_node("cant_filter", cant_filter)
    g.add_node("insufficient", insufficient)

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
    g.add_edge("score", "observability")
    g.add_edge("observability", "report")
    g.add_edge("report", END)

    # Caminos directos al final
    g.add_edge("greeting", END)
    g.add_edge("followup", END)
    g.add_edge("ask_user", END)
    g.add_edge("cant_filter", END)
    g.add_edge("insufficient", END)

    return g.compile(checkpointer=checkpointer)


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
