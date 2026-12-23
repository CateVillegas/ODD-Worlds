"""¿Qué hacer con la excentricidad?

    python -m experiments.eccentricity

Problema: en PSCompPars, muchos planetas tienen excentricidad exactamente 0.
Si ese 0 es una convención (se ajustó la órbita asumiéndola circular) y no
una medición, el modelo aprende la convención.

Paso 1, verificar: ¿los ceros traen error reportado? ¿de qué fuentes vienen?
Paso 2, comparar tres modelos sobre el mismo snapshot:
  - actual:     las 6 variables (solo planetas con las 6 completas)
  - sin_ecc:    5 variables, sin excentricidad (entran también los que no la tienen)
  - indicador:  las 6 + una variable 0/1 "excentricidad medida"

Criterio, fijado antes de ver resultados: si en el modelo actual la
excentricidad es driver de una parte importante del top y para la mayoría
del catálogo es un valor asumido, el modelo está aprendiendo una
convención de reporte y no una propiedad física. Entre los modelos que no
dependen de la convención se prefiere el más simple.
"""

from __future__ import annotations

import pandas as pd

from experiments._io import write
from odd_worlds.catalog.anomaly import analyze
from odd_worlds.catalog.fetch import load_catalog

K = 20
# Fijas acá (y no tomadas de anomaly.FEATURES) porque la conclusión de este
# experimento cambió FEATURES: así el experimento se puede volver a correr.
SIX = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt", "pl_orbeccen"]
NO_ECC = SIX[:-1]


def ecc_assumed(df: pd.DataFrame) -> pd.Series:
    """0 sin error reportado: lo tratamos como asumido, no medido."""
    no_err = df["pl_orbeccenerr1"].isna() & df["pl_orbeccenerr2"].isna()
    return (df["pl_orbeccen"] == 0) & no_err


def top(df: pd.DataFrame, features=None) -> pd.DataFrame:
    out = analyze(df, features=features).head(K)
    return out


def main():
    cat = load_catalog()
    full6 = cat.dropna(subset=SIX).copy()
    full5 = cat.dropna(subset=NO_ECC).copy()

    # ── paso 1 ──
    zeros = full6[full6["pl_orbeccen"] == 0]
    check = {
        "complete_planets": len(full6),
        "ecc_zero": len(zeros),
        "ecc_zero_with_error": int((zeros["pl_orbeccenerr1"].notna() | zeros["pl_orbeccenerr2"].notna()).sum()),
        "ecc_zero_top_sources": zeros["pl_orbeccen_ref"].value_counts().head(5).to_dict(),
        "ecc_missing_in_5var_population": int(full5["pl_orbeccen"].isna().sum()),
    }
    print(check)

    # ── paso 2 ──
    full6["ecc_measured"] = (~ecc_assumed(full6)).astype(float)
    models = {
        "actual": top(full6, SIX),
        "sin_ecc": top(full5, NO_ECC),
        "indicador": top(full6, SIX + ["ecc_measured"]),
    }
    rows = {}
    for name, t in models.items():
        drivers = t["anomaly_type"].str.split(", ")
        rows[name] = {
            "n_planets": len(full5) if name == "sin_ecc" else len(full6),
            "top_ecc_driver": int(drivers.apply(lambda d: "pl_orbeccen" in d).sum()),
            "top_ecc_assumed": int(ecc_assumed(t.dropna(subset=["pl_orbeccen"])).sum()),
            "top_ecc_missing": int(t["pl_orbeccen"].isna().sum()),
            "top_status_ok": int((t["quality_status"] == "ok").sum()),
            "top": t["pl_name"].tolist(),
        }
    names = list(models)
    overlap = {f"{a}∩{b}": len(set(rows[a]["top"]) & set(rows[b]["top"]))
               for i, a in enumerate(names) for b in names[i + 1:]}
    print({k: {kk: vv for kk, vv in v.items() if kk != "top"} for k, v in rows.items()}, overlap)

    md = [
        "# Excentricidad: ¿asumida o medida?, y qué modelo usar\n",
        "## Paso 1: verificación\n",
        f"- Planetas con las 6 variables: {check['complete_planets']}",
        f"- Con excentricidad exactamente 0: {check['ecc_zero']}",
        f"- De esos, con error reportado: {check['ecc_zero_with_error']}",
        "- Fuentes más comunes de esos ceros: " + ", ".join(f"`{k}` ({v})" for k, v in check["ecc_zero_top_sources"].items()),
        f"- Planetas que entran al quitar la excentricidad del modelo (la tenían vacía): {check['ecc_missing_in_5var_population']}\n",
        f"## Paso 2: tres modelos (top {K})\n",
        "| modelo | planetas | top con ecc como driver | top con ecc asumida | top con ecc vacía | top en estado ok |",
        "|---|---|---|---|---|---|",
    ]
    for n, r in rows.items():
        md.append(f"| {n} | {r['n_planets']} | {r['top_ecc_driver']} | {r['top_ecc_assumed']} | "
                  f"{r['top_ecc_missing']} | {r['top_status_ok']} |")
    md.append("\nSuperposición de los top " + str(K) + ": " + ", ".join(f"{k} = {v}" for k, v in overlap.items()))
    write("eccentricity", {"k": K, "check": check, "models": rows, "overlap": overlap}, "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
