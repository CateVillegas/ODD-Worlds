"""Lo que el grafo guarda de cada resultado alcanza para explicarlo en la interfaz."""

import json

from odd_worlds.agent.graph import build_graph
from odd_worlds.catalog.anomaly import FEATURES


def test_cada_resultado_trae_su_atribucion(catalog, fake_llm):
    fake_llm.filters = json.dumps({"conditions": []})
    r = build_graph().invoke({"question": "los más raros", "trace": []})
    row = r["results"][0]
    # Sin los z por variable, la interfaz no puede mostrar en qué es raro.
    assert all(f"z_{f}" in row for f in FEATURES)
    assert "discoverymethod" in row and "disc_year" in row
    # Tipos nativos: lo persiste el checkpointer y lo serializa la API.
    json.dumps(row)
