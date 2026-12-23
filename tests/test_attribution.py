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
    frac = (z["z_pl_eqt"].abs() > 3).mean()
    assert 0.0015 < frac < 0.004, frac


def test_atribucion_en_la_misma_escala_que_el_modelo():
    # Radio log-normal: en escala log es una normal y casi nadie es extremo.
    # En escala cruda, la cola larga hacía "extremo" a un tercio del catálogo.
    from odd_worlds.catalog.anomaly import analyze

    df = _normal_catalog(n=5000)
    df["pl_name"] = [f"p{i}" for i in range(len(df))]
    out = analyze(df)
    assert (out["z_pl_rade"].abs() > 3).mean() < 0.01
    assert {"anomaly_score", "anomaly_type"} <= set(out.columns)


def test_excentricidad_fuera_del_modelo(catalog, monkeypatch):
    # Decisión de experiments/eccentricity.py: el 0 es mayormente asumido,
    # así que no entra al modelo y no puede dejar afuera a quien no la tiene.
    import numpy as np
    from odd_worlds.agent.graph import _format_scored, _to_records
    from odd_worlds.catalog import anomaly, fetch

    assert "pl_orbeccen" not in anomaly.FEATURES
    sin_ecc = catalog.copy()
    sin_ecc.loc[sin_ecc.index[:10], "pl_orbeccen"] = np.nan
    monkeypatch.setattr(fetch, "load_catalog", lambda: sin_ecc)
    assert len(fetch.complete_catalog()) == len(sin_ecc)
    # El informe la sigue mostrando como contexto, aunque falte.
    texto = _format_scored(_to_records(analyze_head(sin_ecc)))
    assert "e=s/d" in texto


def analyze_head(df):
    from odd_worlds.catalog.anomaly import analyze
    # 60 planetas: debajo del piso de comparables del grafo; acá solo importa el formato.
    out = analyze(df.head(60), n_estimators=50, min_comparables=10)
    out.loc[out.index[0], "pl_orbeccen"] = float("nan")
    return out


def test_atribucion_conserva_la_direccion():
    # "Densidad rara" no alcanza para explicar: hay que saber si es por alta
    # o por baja. El signo dice de qué lado de la mediana cae el planeta.
    import numpy as np
    import pandas as pd
    from odd_worlds.catalog.anomaly import attribute, top_two_drivers

    rng = np.random.default_rng(0)
    X = pd.DataFrame({"a": rng.normal(0, 1, 500), "b": rng.normal(0, 1, 500)})
    X.loc[0, "a"], X.loc[1, "a"] = 8.0, -8.0
    z = attribute(X)
    assert z.loc[0, "z_a"] > 3 and z.loc[1, "z_a"] < -3
    # El que más empuja se elige por magnitud, no por signo.
    assert top_two_drivers(z.loc[1], ["z_a", "z_b"]).startswith("a")
