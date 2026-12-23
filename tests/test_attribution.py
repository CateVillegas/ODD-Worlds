"""Atribución: en qué variable es raro un planeta, y cuánto."""

import numpy as np
import pandas as pd

from odd_worlds.catalog.anomaly import FEATURES, attribute, prepare_features


def _normal_catalog(n=200_000, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({c: 10 ** rng.normal(0, 0.5, n) for c in FEATURES})
    df["pl_eqt"] = rng.normal(1000, 200, n)
    df["pl_orbeccen"] = rng.uniform(0, 0.5, n)
    return df


def test_mad_escalada_umbral_3_es_3_sigma():
    # En una normal, |z| > 3σ ocurre ~0,27% de las veces. Con la MAD sin
    # escalar el "3" equivalía a ~2σ y marcaba ~4%.
    z = attribute(prepare_features(_normal_catalog()))
    frac = (z["z_pl_eqt"] > 3).mean()
    assert 0.0015 < frac < 0.004, frac
