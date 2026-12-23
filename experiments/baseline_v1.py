"""Congela el resultado del pipeline v1 antes de cambiar nada.

    python -m experiments.baseline_v1

Guarda el top 20 que producía el modelo original y la fecha del catálogo
usado, para poder comparar cada cambio de la v2 contra un punto fijo.
Se corrió una sola vez, sobre el commit que figura en la salida: para
reproducirlo hay que hacer checkout de ese commit (el código de modelado
cambia en la v2, así que correrlo hoy daría otro resultado).
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from odd_worlds.catalog.anomaly import (
    CATALOG, FEATURES, attribute, flag_quality, prepare_features,
    score_anomalies, top_two_drivers,
)
import pandas as pd

OUT = Path("reports/baseline_v1.json")


def main():
    df = pd.read_csv(CATALOG)
    total = len(df)
    df = df.dropna(subset=FEATURES).copy()
    df["anomaly_score"] = score_anomalies(prepare_features(df))
    z = attribute(df)
    df = pd.concat([df, z], axis=1)
    df["anomaly_type"] = df.apply(lambda r: top_two_drivers(r, z.columns.tolist()), axis=1)
    df["quality_flag"] = flag_quality(df)
    top = df.nlargest(20, "anomaly_score")

    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    # El CSV no trae fecha propia: la del archivo es la de la descarga.
    downloaded = datetime.fromtimestamp(Path(CATALOG).stat().st_mtime, tz=timezone.utc)
    out = {
        "commit": commit,
        "catalog_downloaded_utc": downloaded.isoformat(timespec="seconds"),
        "catalog_rows": total,
        "complete_rows": len(df),
        "top20": [
            {"rank": i, "pl_name": r.pl_name, "score": round(float(r.anomaly_score), 4),
             "anomaly_type": r.anomaly_type, "quality_flag": r.quality_flag}
            for i, r in enumerate(top.itertuples(), 1)
        ],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"baseline guardado en {OUT}")


if __name__ == "__main__":
    main()
