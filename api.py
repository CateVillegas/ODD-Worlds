"""API REST que expone el grafo de LangGraph para el frontend Next.js.

    python api.py          # escucha en 127.0.0.1:8000

Un solo endpoint, POST /chat. Cada conversación tiene un thread_id y el
checkpointer de SQLite guarda su estado entre mensajes (así funcionan las
preguntas de seguimiento).
"""

from __future__ import annotations

import logging
import sqlite3
import uuid
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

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


class ChatResponse(BaseModel):
    answer: str
    trace: list[str]
    thread_id: str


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
    holder = {"graph": graph}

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
        )

    return app


# Para `uvicorn api:app`. No carga nada pesado hasta que el servidor arranca.
app = create_app()


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    # 127.0.0.1 y no 0.0.0.0: sin autenticación, cualquiera en la red local
    # podría usar la API y gastar el crédito de Gemini.
    uvicorn.run(app, host="127.0.0.1", port=8000)
