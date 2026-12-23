"""Los experimentos tienen que medir lo que dicen medir."""

import numpy as np

from odd_worlds.catalog.anomaly import prepare_features, score_anomalies
from tests.conftest import make_catalog


def test_semillas_distintas_dan_bosques_distintos():
    # El test de estabilidad original usaba random_state=42 en todas las
    # corridas: 300 árboles eran un prefijo de 500 y la comparación era
    # consigo misma.
    from experiments.stability import top_sets

    X = prepare_features(make_catalog(n=300))
    names = np.array([f"p{i}" for i in range(len(X))])
    tops = top_sets(X, names, n_estimators=20, seeds=[0, 1, 2], k=20)
    assert len({frozenset(t) for t in tops}) > 1
