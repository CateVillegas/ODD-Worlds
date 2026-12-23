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
