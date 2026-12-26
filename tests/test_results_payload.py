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


def test_los_sospechosos_van_aparte(catalog, fake_llm):
    # Un dato roto es lo más "raro" del catálogo: si comparte el ranking,
    # ocupa los primeros lugares (reports/quality_by_query.md: 16 de 20
    # entre los rocosos). Se muestran aparte, con su motivo; no se esconden.
    catalog.loc[[0, 1, 2], "pl_dens"] = 100.0  # densidad físicamente imposible
    fake_llm.filters = json.dumps({"conditions": []})
    r = build_graph().invoke({"question": "los más raros", "trace": []})
    assert len(r["results"]) == 20
    assert all(x["quality_status"] != "sospechoso" for x in r["results"])
    names = {x["pl_name"] for x in r["suspects"]}
    assert set(catalog.loc[[0, 1, 2], "pl_name"]) <= names
    assert all(x["quality_status"] == "sospechoso" and x["quality_flag"] for x in r["suspects"])


def test_resultados_traen_la_estrella_para_dibujar_el_transito(catalog):
    from odd_worlds.agent import graph
    from odd_worlds.catalog.anomaly import analyze
    rec = graph._to_records(analyze(catalog, n_estimators=50))[0]
    assert rec["st_rad"] is not None and rec["st_teff"] is not None
