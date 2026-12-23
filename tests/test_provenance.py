"""Procedencia: qué valores midió alguien y cuáles completó el archivo."""

import pandas as pd

from odd_worlds.catalog import fetch

ANCHOR = '<a refstr={ref} href=https://x target=ref>Algo</a>'


def test_reflink_se_reduce_al_identificador():
    raw = pd.DataFrame({
        "pl_name": ["a", "b", "c"],
        "pl_bmasse_reflink": [ANCHOR.format(ref="CALCULATED_VALUE"),
                              ANCHOR.format(ref="SMITH_ET_AL__2020"), None],
    })
    out = fetch.compact_references(raw)
    assert list(out["pl_bmasse_ref"].fillna("—")) == ["CALCULATED_VALUE", "SMITH_ET_AL__2020", "—"]
    assert "pl_bmasse_reflink" not in out.columns


def test_origen_de_masa_y_radio():
    from odd_worlds.catalog.anomaly import provenance

    df = pd.DataFrame({
        "pl_bmassprov": ["Mass", "Msini", "M-R relationship", "Mass"],
        "pl_bmasse_ref": ["X", "Y", "CALCULATED_VALUE", "Z"],
        "pl_rade_ref": ["X", "Y", "Z", "CALCULATED_VALUE"],
    })
    p = provenance(df)
    assert list(p["mass_source"]) == ["medida", "msini", "calculada", "medida"]
    assert list(p["radius_calculated"]) == [False, False, False, True]
