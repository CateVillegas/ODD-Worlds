"""Análisis directo: filtros estructurados, sin LLM.

El lenguaje natural es un atajo para armar filtros, no una dependencia. Con
los filtros en la mano (editados en la interfaz, o desde un script), el
análisis corre los mismos nodos del grafo y no gasta ni una llamada.
"""

import json
import sqlite3

from fastapi.testclient import TestClient
from langgraph.checkpoint.sqlite import SqliteSaver

from odd_worlds.agent import graph


def test_analisis_directo_no_llama_al_llm(catalog, fake_llm):
    corte = float(catalog.pl_rade.quantile(0.6))
    st = graph.run_analysis([{"column": "pl_rade", "high": corte}])
    assert fake_llm.prompts == []
    assert st["results"] and st["recommendations"] is not None
    pasos = [s.split(" ")[0] for s in st["trace"]]
    assert pasos == ["query", "score", "observability"]


def test_analisis_directo_tambien_afloja(catalog, fake_llm):
    # El ciclo es el mismo: si no alcanza, afloja y lo dice.
    corte = float(catalog.pl_rade.quantile(0.15))
    st = graph.run_analysis([{"column": "pl_rade", "high": corte}])
    assert st["relaxed"]
    assert fake_llm.prompts == []


def _client(tmp_path):
    from api import create_app
    conn = sqlite3.connect(tmp_path / "c.db", check_same_thread=False)
    g = graph.build_graph(checkpointer=SqliteSaver(conn=conn))
    return TestClient(create_app(graph=g))


def test_api_analyze_valida_y_devuelve_datos(tmp_path, catalog, fake_llm):
    c = _client(tmp_path)
    r = c.post("/analyze", json={"filters": [{"column": "pl_rade", "low": 1.0}]})
    assert r.status_code == 200
    body = r.json()
    assert body["analysis"]["status"] == "scored" and body["analysis"]["results"]
    assert body["thread_id"]
    assert c.post("/analyze", json={"filters": [{"column": "pl_secreta", "low": 1}]}).status_code == 422
    assert fake_llm.prompts == []


def test_seguimiento_ve_los_filtros_editados(tmp_path, catalog, fake_llm):
    # Si el usuario corrige los filtros a mano, la siguiente pregunta de
    # seguimiento tiene que hablar de ESE análisis, no del anterior.
    c = _client(tmp_path)
    fake_llm.filters = json.dumps({"conditions": []})
    t = c.post("/chat", json={"message": "buscame raros"}).json()["thread_id"]
    nuevo = c.post("/analyze", json={"filters": [{"column": "pl_rade", "low": 2.0}],
                                     "thread_id": t}).json()["analysis"]["results"][0]["pl_name"]
    c.post("/chat", json={"message": "contame mas del primero", "thread_id": t})
    contexto = fake_llm.prompts[-1]
    assert nuevo in contexto
