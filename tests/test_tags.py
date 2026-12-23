"""Etiquetas de contexto: qué clase de raro es un planeta, con criterios publicados.

El score dice "raro"; la etiqueta dice si ese "raro" ya tiene nombre en la
literatura. Solo se ponen con valores medidos: una masa calculada por una
fórmula no puede hacer a un planeta "casi enana marrón".
"""

import pandas as pd

from odd_worlds.catalog.anomaly import context_tags

JUP = 317.83  # masas terrestres por masa de Júpiter


def _row(**kw):
    base = {"pl_orbper": 10.0, "pl_rade": 2.0, "pl_bmasse": 5.0, "pl_dens": 3.0, "pl_eqt": 800.0,
            "pl_bmassprov": "Mass", "pl_bmasse_ref": "PAPER", "pl_rade_ref": "PAPER"}
    return {**base, **kw}


def _tags(*rows):
    return context_tags(pd.DataFrame(list(rows))).tolist()


def test_etiquetas_con_criterio_publicado():
    t = _tags(_row(),
              _row(pl_bmasse=14 * JUP, pl_rade=12.0, pl_dens=40.0),
              _row(pl_orbper=0.5),
              _row(pl_bmasse=8.0, pl_rade=7.0, pl_dens=0.13))
    assert t[0] == []
    assert any("enana marrón" in x for x in t[1])
    assert any("ultracorto" in x for x in t[2])
    assert any("super-puff" in x for x in t[3])


def test_sin_etiquetas_con_valores_calculados():
    t = _tags(_row(pl_bmasse=14 * JUP, pl_rade=12.0, pl_bmassprov="M-R relationship",
                   pl_bmasse_ref="CALCULATED_VALUE"),
              _row(pl_bmasse=8.0, pl_rade=7.0, pl_dens=0.13, pl_rade_ref="CALCULATED_VALUE"))
    assert t == [[], []]


def test_los_resultados_traen_sus_etiquetas(catalog):
    from odd_worlds.agent import graph

    st = {"filters": [], "trace": []}
    out = graph.score(st)
    assert all(isinstance(r["tags"], list) for r in out["results"])
