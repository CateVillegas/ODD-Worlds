"""Cada planeta se compara solo en lo que se midió.

A la mitad del catálogo el archivo le completó la masa o el radio con una
fórmula. reports/measured_only.md muestra que esos valores cambian qué
planetas medidos parecen raros. Estos tests fijan la regla: un valor
calculado no entra al modelo, ni para puntuar a su planeta ni para enseñarle
al modelo qué es normal.
"""

import json

import numpy as np

from odd_worlds.catalog.anomaly import analyze
from tests.conftest import make_catalog

CALC = "CALCULATED_VALUE"


def _catalog(n_mass_calc: int, n=400):
    """Los primeros n_mass_calc con masa calculada; el resto, todo medido."""
    df = make_catalog(n=n).reset_index(drop=True)
    df["pl_bmassprov"] = "Mass"
    df["pl_bmasse_ref"], df["pl_rade_ref"] = "PAPER", "PAPER"
    df.loc[: n_mass_calc - 1, ["pl_bmassprov", "pl_bmasse_ref"]] = ["M-R relationship", CALC]
    return df


def test_la_masa_calculada_no_cambia_el_score_de_su_planeta():
    df = _catalog(150)
    otro = df.copy()
    otro.loc[0, ["pl_bmasse", "pl_dens"]] *= 50  # la fórmula pudo haber dado cualquier cosa
    a = analyze(df).loc[0, "anomaly_score"]
    b = analyze(otro).loc[0, "anomaly_score"]
    assert a == b


def test_los_calculados_no_le_ensenan_al_modelo_que_es_normal():
    df = _catalog(150)
    otro = df.copy()
    otro.loc[:149, ["pl_bmasse", "pl_dens"]] *= 1000
    medidos = df.index[150:]
    a = analyze(df).loc[medidos, "anomaly_score"]
    b = analyze(otro).loc[medidos, "anomaly_score"]
    assert np.allclose(a, b)


def test_cada_planeta_dice_en_que_se_comparo_y_no_se_explica_con_lo_calculado():
    r = analyze(_catalog(150))
    calc, med = r.loc[r.index < 150], r.loc[r.index >= 150]
    assert (calc["compared_on"] == "sin_masa").all()
    assert (med["compared_on"] == "completo").all()
    assert calc[["z_pl_bmasse", "z_pl_dens"]].isna().all().all()
    assert not calc["anomaly_type"].str.contains("pl_bmasse|pl_dens").any()
    assert r["anomaly_score"].between(0, 1).all()


def test_sin_suficientes_comparables_se_compara_en_menos_variables():
    # 50 con todo medido no alcanzan para la comparación completa: se comparan
    # con los demás en período, radio y temperatura, que sí tienen todos.
    r = analyze(_catalog(350), min_comparables=100)
    assert (r["compared_on"] == "sin_masa").all()
    assert r["anomaly_score"].notna().all()


def test_si_ninguna_comparacion_alcanza_no_se_puntua(catalog, fake_llm, monkeypatch):
    from odd_worlds.agent.graph import build_graph

    # Mitad con radio calculado (velocidad radial), mitad con masa calculada:
    # no hay ningún grupo que comparta sus variables medidas.
    catalog["pl_bmassprov"] = "Mass"
    catalog["pl_bmasse_ref"], catalog["pl_rade_ref"] = "PAPER", "PAPER"
    catalog.loc[:199, "pl_rade_ref"] = CALC
    catalog.loc[200:, ["pl_bmassprov", "pl_bmasse_ref"]] = ["M-R relationship", CALC]
    corte = float(catalog.pl_orbper.quantile(0.4))  # ~160 planetas, ~80 por grupo
    fake_llm.filters = json.dumps({"conditions": [{"column": "pl_orbper", "high": corte}]})
    r = build_graph().invoke({"question": "periodos cortos", "trace": []})
    assert not r.get("results")
    assert any(s.startswith("insufficient") for s in r["trace"])
    assert "comparables" in r["answer"]
