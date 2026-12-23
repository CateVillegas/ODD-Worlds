"""Calidad: sospechoso, valor calculado, sin error reportado y ok son cosas distintas."""

import numpy as np
import pandas as pd

from odd_worlds.catalog.anomaly import FEATURES, flag_quality, prepare_features
from tests.conftest import make_catalog


def _status(df):
    return flag_quality(df, prepare_features(df))["quality_status"]


def test_estados_de_calidad():
    df = make_catalog(n=200).reset_index(drop=True)
    df["pl_bmassprov"] = "Mass"
    df["pl_bmasse_ref"], df["pl_rade_ref"] = "PAPER", "PAPER"
    # 0: controvertido · 1: error enorme · 2: masa calculada · 3: sin errores · 4: ok
    df.loc[0, "pl_controv_flag"] = 1
    df.loc[1, "pl_radeerr1"] = df.loc[1, "pl_rade"] * 20
    df.loc[2, ["pl_bmassprov", "pl_bmasse_ref"]] = ["M-R relationship", "CALCULATED_VALUE"]
    df.loc[3, [f"{c}err{i}" for c in FEATURES for i in (1, 2)]] = np.nan
    s = _status(df)
    assert list(s[:5]) == ["sospechoso", "sospechoso", "valor calculado", "sin error reportado", "ok"]


def test_sin_error_no_cuenta_como_limpio():
    df = make_catalog(n=100)
    df[[f"{c}err{i}" for c in FEATURES for i in (1, 2)]] = np.nan
    assert (_status(df) == "sin error reportado").all()


def test_la_calidad_no_depende_de_la_pregunta(catalog, fake_llm):
    # Un error de medición es del planeta, no de la consulta. Medido contra
    # la dispersión del subconjunto, entre los rocosos (donde el radio varía
    # poco) la mitad del catálogo real quedaba "sospechoso"; sobre todos, el 5%.
    import json

    from odd_worlds.agent.graph import build_graph
    from odd_worlds.catalog.anomaly import analyze
    from odd_worlds.catalog.fetch import complete_catalog

    from odd_worlds.catalog.anomaly import robust_sigma

    corte = float(catalog.pl_rade.quantile(0.4))
    chicos = catalog.pl_rade <= corte
    s_full = robust_sigma(prepare_features(catalog))["pl_rade"]
    s_sub = robust_sigma(prepare_features(catalog[chicos]))["pl_rade"]
    assert s_sub < s_full
    # Un error, en escala log, justo entre medio sigma del subconjunto y
    # medio sigma del catálogo: sospechoso solo si se mide contra el subconjunto.
    e = 0.5 * (0.5 * s_sub + 0.5 * s_full)
    idx = catalog.index[chicos][:10]
    catalog.loc[idx, "pl_radeerr1"] = (10 ** e - 1) * catalog.loc[idx, "pl_rade"]

    full = analyze(complete_catalog()).set_index("pl_name")["quality_status"]
    fake_llm.filters = json.dumps({"conditions": [{"column": "pl_rade", "high": corte}]})
    r = build_graph().invoke({"question": "chicos", "trace": []})
    for row in r["results"] + r.get("suspects", []):
        assert row["quality_status"] == full[row["pl_name"]], row["pl_name"]
