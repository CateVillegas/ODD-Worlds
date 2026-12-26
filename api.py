"""API REST que expone el grafo de LangGraph para el frontend Next.js.

    python api.py          # escucha en 127.0.0.1:8000

Tres endpoints:
  POST /chat        una pregunta. Devuelve el texto y, si ese turno analizó
                    el catálogo, los datos del análisis (para la tabla).
  POST /analyze     filtros explícitos (los que el usuario editó). Corre el
                    tramo determinista del grafo: no llama al LLM.
  GET  /population  los planetas con las variables del modelo completas,
                    para dibujar dónde cae cada resultado.

Cada conversación tiene un thread_id y el checkpointer de SQLite guarda su
estado entre mensajes (así funcionan las preguntas de seguimiento).
"""

from __future__ import annotations

import logging
import sqlite3
import uuid
from contextlib import asynccontextmanager
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from odd_worlds.catalog.filters import Condition
from odd_worlds.paths import DATA, ROOT

# La key de Gemini se lee de .env la primera vez que se llama al modelo.
load_dotenv(ROOT / ".env")

log = logging.getLogger("orbit.api")

DB_PATH = DATA / "conversations.db"

# Tope de longitud: cada mensaje termina en hasta 3 llamadas a Gemini y el
# crédito es limitado. 2000 caracteres sobran para cualquier pregunta real.
MAX_MESSAGE_CHARS = 2000


class ChatRequest(BaseModel):
    message: str = Field(max_length=MAX_MESSAGE_CHARS)
    thread_id: str = Field("", max_length=64)

    @field_validator("message")
    @classmethod
    def _no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("mensaje vacío")
        return v.strip()


class AnalyzeRequest(BaseModel):
    # Condition valida columnas y métodos: lo mismo que se le exige al LLM.
    filters: list[Condition] = Field(default_factory=list, max_length=12)
    thread_id: str = Field("", max_length=64)


class Analysis(BaseModel):
    """Los datos de un análisis. El texto del informe los resume; estos son
    los que la interfaz muestra en la tabla y se pueden exportar."""
    status: Literal["scored", "insufficient"]
    filters: list[dict[str, Any]]
    subset_size: int | None
    relaxed: list[str]
    results: list[dict[str, Any]]
    suspects: list[dict[str, Any]]
    # Cuántos se apartaron en total: suspects trae solo los más raros.
    suspects_total: int = 0
    recommendations: list[dict[str, Any]]
    # Cuántos planetas se compararon en cada grupo de variables medidas.
    comparable: dict[str, int] = Field(default_factory=dict)


class Exploration(BaseModel):
    """Una búsqueda en el catálogo: filtros, orden y la lista. Cada fila
    tiene la misma forma que un resultado de análisis (rareza frente al
    catálogo, calidad, JWST), así la interfaz usa la misma ficha."""
    filters: list[dict[str, Any]]
    sort_by: str | None
    descending: bool
    total: int
    rows: list[dict[str, Any]]


class ChatResponse(BaseModel):
    answer: str
    trace: list[str]
    thread_id: str
    intent: str | None = None
    analysis: Analysis | None = None
    exploration: Exploration | None = None


def _analysis(state: dict) -> Analysis | None:
    """Solo si este turno consultó el catálogo. El checkpointer conserva los
    resultados del turno anterior; un seguimiento no debe mostrarlos como
    si fueran nuevos. La traza arranca vacía en cada turno, así que dice
    qué pasó en este."""
    trace = state.get("trace", [])
    if not any(step.startswith("query") for step in trace):
        return None
    # "score" puede correr y no encontrar comparables: puntuó si siguió a observability.
    scored = any(step.startswith("observability") for step in trace)
    return Analysis(
        status="scored" if scored else "insufficient",
        filters=state.get("filters", []),
        subset_size=state.get("subset_size"),
        relaxed=state.get("relaxed", []),
        results=state.get("results", []) if scored else [],
        suspects=state.get("suspects", []) if scored else [],
        suspects_total=state.get("n_suspects", len(state.get("suspects", []))) if scored else 0,
        recommendations=state.get("recommendations", []) if scored else [],
        comparable=state.get("comparable") or {},
    )


def _exploration(state: dict) -> Exploration | None:
    """Solo si este turno exploró: igual que con el análisis, el
    checkpointer conserva la lista anterior y un seguimiento no la repite."""
    if not any(step.startswith("explore →") for step in state.get("trace", [])):
        return None
    q = state.get("explore") or {}
    return Exploration(filters=q.get("conditions", []), sort_by=q.get("sort_by"),
                       descending=q.get("descending", True), total=q.get("total", 0),
                       rows=state.get("listing", []))


def _population() -> dict:
    """Columnas en vez de filas (pesa la mitad) y 4 cifras significativas:
    es para un gráfico, no para recalcular nada. Van las variables del
    modelo y las filtrables, para marcar qué planetas entran en la pregunta.
    Los vacíos van como null: NaN no es JSON válido."""
    import json
    import math

    import pandas as pd

    from odd_worlds.catalog.anomaly import FEATURES
    from odd_worlds.catalog.fetch import META, complete_catalog
    from odd_worlds.catalog.filters import NUMERIC

    df = complete_catalog()
    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    cols = list(dict.fromkeys([*FEATURES, *NUMERIC]))

    def num(v):
        return None if v is None or math.isnan(v) else float(f"{v:.4g}")

    # Rareza de cada planeta frente a todo el catálogo, con el mismo modelo
    # que el grafo: la portada hace brillar a los raros y eso tiene que salir
    # del cálculo, no de una lista elegida a mano. Los sospechosos van sin
    # rareza: un dato roto no es un mundo raro.
    # Es la misma rareza que usa una exploración del grafo, calculada una vez.
    from odd_worlds.agent.graph import global_scores
    scored = global_scores().reindex(df["pl_name"])
    suspect = scored["quality_status"].eq("sospechoso").to_numpy()
    rarity = scored["anomaly_score"].where(~suspect)
    # Ya observado = alguna observación del JWST aprobada, con las mismas
    # columnas que usa el grafo para descartar recomendaciones.
    from odd_worlds.agent.graph import JWST_COLS
    present = [c for c in JWST_COLS if c in df.columns]
    jwst = df[present].fillna(0).sum(axis=1).gt(0) if present else pd.Series(False, index=df.index)

    return {
        "catalog": {"downloaded_utc": meta.get("downloaded_utc"), "rows": meta.get("rows")},
        "pl_name": df["pl_name"].tolist(),
        "rarity": [num(v) for v in rarity],
        "suspect": [bool(v) for v in suspect],
        "jwst": [bool(v) for v in jwst],
        "discoverymethod": df["discoverymethod"].tolist(),
        "columns": {c: [num(v) for v in df[c]] for c in cols},
    }


def _default_graph():
    """El grafo real con persistencia en SQLite. Lo pesado (modelo de
    embeddings) se carga recién al arrancar el servidor, no al importar."""
    from langgraph.checkpoint.sqlite import SqliteSaver

    from odd_worlds.agent.graph import build_graph
    from odd_worlds.kb.search import load as preload_kb

    log.info("cargando modelo de embeddings…")
    preload_kb()  # para que la primera pregunta no pague la carga
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    return build_graph(checkpointer=SqliteSaver(conn=conn))


def create_app(graph=None) -> FastAPI:
    """graph: en los tests se inyecta uno falso; si no, se arma el real al arrancar."""
    holder = {"graph": graph, "population": None}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if holder["graph"] is None:
            holder["graph"] = _default_graph()
        yield

    app = FastAPI(title="ORBIT API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

    @app.post("/chat", response_model=ChatResponse)
    def chat(req: ChatRequest):
        thread_id = req.thread_id or uuid.uuid4().hex[:12]
        try:
            result = holder["graph"].invoke(
                {"question": req.message, "trace": []},
                config={"configurable": {"thread_id": thread_id}},
            )
        except Exception:
            # El detalle va al log del servidor, no al cliente: un mensaje de
            # excepción puede traer rutas, claves o pedazos de prompts.
            # Y es un 500, no un 200 con texto de disculpa: un error no es
            # una respuesta y no debe quedar en el historial como si lo fuera.
            log.exception("error procesando el mensaje (thread %s)", thread_id)
            raise HTTPException(status_code=500, detail="error interno procesando la pregunta")
        return ChatResponse(
            answer=result.get("answer", "No pude generar una respuesta."),
            trace=result.get("trace", []),
            thread_id=thread_id,
            intent=result.get("intent"),
            analysis=_analysis(result),
            exploration=_exploration(result),
        )

    @app.post("/analyze", response_model=ChatResponse)
    def analyze(req: AnalyzeRequest):
        from odd_worlds.agent.graph import ANALYSIS_KEYS, run_analysis
        from odd_worlds.catalog.filters import describe

        thread_id = req.thread_id or uuid.uuid4().hex[:12]
        try:
            state = run_analysis([c.model_dump() for c in req.filters])
            # El análisis editado pasa a ser "el último análisis" de la
            # conversación: un seguimiento tiene que hablar de este.
            g = holder["graph"]
            if hasattr(g, "update_state"):
                values = {k: state[k] for k in ANALYSIS_KEYS if k in state}
                values["question"] = "filtros editados: " + describe(state["filters"])
                g.update_state({"configurable": {"thread_id": thread_id}}, values, as_node="report")
        except Exception:
            log.exception("error en el análisis directo (thread %s)", thread_id)
            raise HTTPException(status_code=500, detail="error interno en el análisis")
        return ChatResponse(answer=state.get("answer", ""), trace=state.get("trace", []),
                            thread_id=thread_id, intent="analysis", analysis=_analysis(state))

    @app.get("/population")
    def population():
        # Se arma una vez: el catálogo no cambia mientras corre el servidor.
        if holder["population"] is None:
            holder["population"] = _population()
        return holder["population"]

    return app


# Para `uvicorn api:app`. No carga nada pesado hasta que el servidor arranca.
app = create_app()


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    # 127.0.0.1 y no 0.0.0.0: sin autenticación, cualquiera en la red local
    # podría usar la API y gastar el crédito de Gemini.
    uvicorn.run(app, host="127.0.0.1", port=8000)
