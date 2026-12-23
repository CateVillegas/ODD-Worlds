"""Baja el catálogo de exoplanetas del NASA Exoplanet Archive.

    python -m odd_worlds.catalog.fetch            # baja solo si no hay snapshot
    python -m odd_worlds.catalog.fetch --force    # baja de nuevo

Usa la tabla PSCompPars: una fila por planeta, con el mejor valor
disponible de cada parámetro. Ojo con "mejor valor": cuando no hay masa o
radio medidos, el archivo los COMPLETA con una relación masa-radio
(Chen & Kipping 2017) y lo marca en las columnas de referencia. Por eso se
bajan también pl_bmassprov y las referencias de cada variable del modelo
(ver docs/pscp_calc.html del archivo).

El resultado es un snapshot versionado en el repo (data/catalog/) con su
meta.json: el catálogo cambia todas las semanas y sin el snapshot ningún
número del proyecto sería reproducible.
"""

from __future__ import annotations

import io
import json
import sys
from datetime import datetime, timezone
from functools import lru_cache

import pandas as pd
import requests

from odd_worlds.paths import DATA

CATALOG_DIR = DATA / "catalog"
CATALOG = CATALOG_DIR / "pscomppars.csv"
META = CATALOG_DIR / "meta.json"

TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

MODEL_VARS = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt", "pl_orbeccen"]

COLUMNS = [
    # ── identificación ──
    "pl_name", "hostname", "discoverymethod", "disc_year",

    # ── las 6 variables del modelo de anomalías ──
    *MODEL_VARS,

    # ── incertidumbres de esas 6 (para marcar mediciones dudosas) ──
    *[f"{v}err{i}" for v in MODEL_VARS for i in (1, 2)],

    # ── procedencia: medido o calculado por el archivo ──
    "pl_bmassprov",                       # Mass / Msini / M-R relationship
    *[f"{v}_reflink" for v in MODEL_VARS],

    # ── observabilidad (métricas estándar de Kempton+2018) ──
    "pl_tsm", "pl_esm",

    # ── observaciones del JWST ya aprobadas ──
    "pl_nobs_jwst_tran", "pl_nobs_jwst_e", "pl_nobs_jwst_di", "pl_nobs_jwst_pc",

    # ── controversia ──
    "pl_controv_flag",

    # ── estrella (contexto y filtros) ──
    "st_teff", "st_rad", "st_mass", "sy_vmag", "sy_kmag",
]

QUERY = f"SELECT {','.join(COLUMNS)} FROM pscomppars"


def compact_references(df: pd.DataFrame) -> pd.DataFrame:
    """Los *_reflink vienen como un <a> de HTML. Del link solo importa el
    identificador (refstr): CALCULATED_VALUE marca un valor completado por
    el archivo; cualquier otro es la publicación de donde salió el dato.
    Se guarda solo eso, como <variable>_ref.
    """
    df = df.copy()
    for col in [c for c in df.columns if c.endswith("_reflink")]:
        ref = df[col].astype("string").str.extract(r"refstr=([A-Za-z0-9_]+)", expand=False)
        df[col.removesuffix("_reflink") + "_ref"] = ref
        df = df.drop(columns=col)
    return df


@lru_cache(maxsize=1)
def load_catalog() -> pd.DataFrame:
    """El catálogo en memoria, leído una sola vez por proceso.

    Quien lo use no debe modificarlo: filtrar devuelve copias.
    """
    if not CATALOG.exists():
        raise FileNotFoundError(f"falta {CATALOG}: corré python -m odd_worlds.catalog.fetch")
    return pd.read_csv(CATALOG)


def complete_catalog() -> pd.DataFrame:
    """Solo los planetas con las variables del modelo completas."""
    from odd_worlds.catalog.anomaly import FEATURES

    return load_catalog().dropna(subset=FEATURES)


def download(force: bool = False) -> pd.DataFrame:
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    if CATALOG.exists() and not force:
        df = pd.read_csv(CATALOG)
        print(f"snapshot existente: {len(df)} planetas en {CATALOG} (usá --force para bajar de nuevo)")
        return df

    print("bajando catálogo del NASA Exoplanet Archive…")
    resp = requests.get(
        TAP_URL,
        params={"query": QUERY, "format": "csv"},
        timeout=180,
        headers={"User-Agent": "odd-worlds/0.2"},
    )
    resp.raise_for_status()
    # El TAP devuelve los errores de la query como XML con status 200.
    if resp.text.lstrip().startswith("<"):
        raise RuntimeError(f"el archivo devolvió un error:\n{resp.text[:500]}")

    df = compact_references(pd.read_csv(io.StringIO(resp.text)))
    df.to_csv(CATALOG, index=False)
    META.write_text(json.dumps({
        "source": TAP_URL,
        "table": "pscomppars",
        "query": QUERY,
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": len(df),
        "note": "*_reflink reducidos a su refstr (columnas *_ref)",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"descargado: {len(df)} planetas → {CATALOG}")
    print(f"con las 6 variables completas: {len(df.dropna(subset=MODEL_VARS))}")
    return df


if __name__ == "__main__":
    download(force="--force" in sys.argv)
