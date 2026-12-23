"""Observabilidad: raro no alcanza, tiene que poder mirarse y no estar ya mirado."""

import json

import numpy as np

from odd_worlds.agent import graph


def _results():
    base = {"anomaly_score": 0.9, "anomaly_type": "pl_rade, pl_bmasse", "quality_flag": "",
            "pl_orbper": 3.0, "pl_rade": 2.0, "pl_bmasse": 5.0, "pl_dens": 3.0, "pl_eqt": 900.0,
            "pl_orbeccen": None, "pl_esm": 5.0, "mass_source": "medida", "mass_rel_err": 0.1}
    rows = [
        # nombre, estado, tsm, observaciones JWST
        ("A", "ok", 50.0, 0),
        ("B", "ok", 150.0, 0),
        ("C", "ok", 300.0, 4),           # ya observado por JWST
        ("D", "sospechoso", 400.0, 0),   # dato roto: no se recomienda
        ("E", "valor calculado", 90.0, 0),
        ("F", "ok", None, 0),            # sin TSM: no se puede priorizar
    ]
    out = [{**base, "pl_name": n, "quality_status": s, "pl_tsm": t, "jwst_obs": j} for n, s, t, j in rows]
    out[4].update(mass_source="calculada", mass_rel_err=None)
    return out


def test_recomendaciones_filtran_y_ordenan_por_tsm(catalog):
    out = graph.observability({"results": _results(), "trace": []})
    recs = out["recommendations"]
    # Primero los que tienen la masa medida (listos para proponer), por TSM;
    # después los que necesitan medir la masa antes.
    assert [r["pl_name"] for r in recs] == ["B", "A", "E"]
    # El percentil se calcula contra el catálogo, no se inventa un umbral.
    assert all(0 <= r["tsm_percentile"] <= 100 for r in recs)


def test_sin_masa_medida_no_esta_listo_para_proponer(catalog):
    # Batalha et al. 2019 (ApJL 885, L25): para interpretar el espectro de
    # una atmósfera hace falta la masa con error menor a ~50%. Un planeta con
    # la masa calculada por una fórmula primero necesita velocidad radial.
    base = _results()[0]
    rows = [
        {**base, "pl_name": "calc", "pl_tsm": 400.0, "mass_source": "calculada", "mass_rel_err": None},
        {**base, "pl_name": "imprecisa", "pl_tsm": 300.0, "mass_rel_err": 0.8},
        {**base, "pl_name": "medida", "pl_tsm": 20.0, "mass_rel_err": 0.3},
    ]
    recs = graph.observability({"results": rows, "trace": []})["recommendations"]
    assert [r["pl_name"] for r in recs] == ["medida", "calc", "imprecisa"]
    ready = {r["pl_name"]: r["mass_ready"] for r in recs}
    assert ready == {"medida": True, "calc": False, "imprecisa": False}
    assert "masa" in graph._format_recommendations(recs)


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
