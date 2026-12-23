"""Observabilidad: raro no alcanza, tiene que poder mirarse y no estar ya mirado."""

import json

import numpy as np

from odd_worlds.agent import graph


def _results():
    base = {"anomaly_score": 0.9, "anomaly_type": "pl_rade, pl_bmasse", "quality_flag": "",
            "pl_orbper": 3.0, "pl_rade": 2.0, "pl_bmasse": 5.0, "pl_dens": 3.0, "pl_eqt": 900.0,
            "pl_orbeccen": None, "pl_esm": 5.0}
    rows = [
        # nombre, estado, tsm, observaciones JWST
        ("A", "ok", 50.0, 0),
        ("B", "ok", 150.0, 0),
        ("C", "ok", 300.0, 4),           # ya observado por JWST
        ("D", "sospechoso", 400.0, 0),   # dato roto: no se recomienda
        ("E", "valor calculado", 90.0, 0),
        ("F", "ok", None, 0),            # sin TSM: no se puede priorizar
    ]
    return [{**base, "pl_name": n, "quality_status": s, "pl_tsm": t, "jwst_obs": j} for n, s, t, j in rows]


def test_recomendaciones_filtran_y_ordenan_por_tsm(catalog):
    out = graph.observability({"results": _results(), "trace": []})
    recs = out["recommendations"]
    assert [r["pl_name"] for r in recs] == ["B", "E", "A"]
    # El percentil se calcula contra el catálogo, no se inventa un umbral.
    assert all(0 <= r["tsm_percentile"] <= 100 for r in recs)


def test_el_informe_recibe_observabilidad(catalog, fake_llm):
    fake_llm.filters = json.dumps({"conditions": []})
    graph.build_graph().invoke({"question": "buscame raros", "trace": []})
    prompt = fake_llm.prompts[-1]
    assert "TSM" in prompt and "JWST" in prompt
    assert "Recomendados para observar" in prompt


def test_registro_trae_observaciones_jwst(catalog):
    from odd_worlds.catalog.anomaly import analyze
    recs = graph._to_records(analyze(catalog, n_estimators=50))
    assert all("jwst_obs" in r for r in recs)
