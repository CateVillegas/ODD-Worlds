"""API REST que expone el grafo de LangGraph para el frontend Next.js."""

from __future__ import annotations

import os
import sqlite3
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

import odd_worlds.agent.graph as graph_module
from odd_worlds.agent.graph import build_graph
from odd_worlds.kb.search import load as preload_kb

graph_module._client = graph_module.genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY", ""),
)

print("cargando modelo de embeddings...", flush=True)
preload_kb()
print("listo", flush=True)

import pandas as pd
from langgraph.checkpoint.sqlite import SqliteSaver

DB_PATH = Path("data/conversations.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

_conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
_saver = SqliteSaver(conn=_conn)
_graph = build_graph(checkpointer=_saver)

_catalog = pd.read_csv("data/cache/pscomppars.csv", comment="#")

_SHOW_COLS = {
    "pl_name": "name",
    "hostname": "hostStar",
    "discoverymethod": "method",
    "disc_year": "discoveryYear",
    "pl_rade": "radius",
    "pl_bmasse": "mass",
    "pl_eqt": "temperature",
    "pl_orbper": "orbitalPeriod",
    "pl_dens": "density",
    "pl_tsm": "tsm",
    "pl_esm": "esm",
    "pl_controv_flag": "controversial",
}

app = FastAPI(title="ORBIT API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    thread_id: str = ""


class ChatResponse(BaseModel):
    answer: str
    trace: list[str]
    thread_id: str


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    thread_id = req.thread_id or uuid.uuid4().hex[:12]

    try:
        result = _graph.invoke(
            {"question": req.message, "trace": []},
            config={"configurable": {"thread_id": thread_id}},
        )
        answer = result.get("answer", "No pude generar una respuesta.")
        trace = result.get("trace", [])
    except Exception as e:
        print(f"[chat] error: {e}", flush=True)
        answer = "Hubo un error procesando tu pregunta. Probá de nuevo."
        trace = [f"error: {e}"]

    return ChatResponse(answer=answer, trace=trace, thread_id=thread_id)


@app.get("/dataset")
def dataset():
    existing = [c for c in _SHOW_COLS if c in _catalog.columns]
    df = _catalog[existing].copy()
    df.columns = [_SHOW_COLS[c] for c in existing]
    records = df.head(500).to_dict(orient="records")
    return {"planets": records, "total": len(_catalog)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
