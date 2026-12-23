"""Conversación persistida: un análisis y una pregunta de seguimiento
en el mismo thread, con el checkpointer real de SQLite.
"""

import sqlite3

import pandas as pd
from langgraph.checkpoint.sqlite import SqliteSaver

from odd_worlds.agent.graph import build_graph


def _sin_dataframes(values: dict) -> bool:
    return not any(isinstance(v, (pd.DataFrame, pd.Series)) for v in values.values())


def test_analisis_y_followup_en_el_mismo_thread(tmp_path, catalog, fake_llm):
    conn = sqlite3.connect(tmp_path / "conv.db", check_same_thread=False)
    graph = build_graph(checkpointer=SqliteSaver(conn=conn))
    cfg = {"configurable": {"thread_id": "t1"}}

    r1 = graph.invoke({"question": "buscame planetas raros", "trace": []}, config=cfg)
    assert any(step.startswith("report") for step in r1["trace"])

    r2 = graph.invoke({"question": "contame mas del primero", "trace": []}, config=cfg)
    assert "followup → respuesta sobre datos previos" in r2["trace"]
    # La traza es por turno: no arrastra los pasos del análisis anterior.
    assert not any(step.startswith("report") for step in r2["trace"])

    assert _sin_dataframes(graph.get_state(cfg).values)
