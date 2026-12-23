"""Salida común de los experimentos: un JSON (para máquinas) y un Markdown
(para humanos) en reports/, con la fecha del snapshot del catálogo usado.
Los números que aparecen en el README y la bitácora salen de estos archivos.
"""

from __future__ import annotations

import json
import subprocess

from odd_worlds.catalog.fetch import META
from odd_worlds.paths import ROOT

REPORTS = ROOT / "reports"


def catalog_info() -> dict:
    meta = json.loads(META.read_text(encoding="utf-8"))
    return {"catalog_downloaded_utc": meta["downloaded_utc"], "catalog_rows": meta["rows"]}


def commit() -> str:
    """Commit del código que generó el reporte; '-dirty' si había cambios sin
    commitear en el paquete o los experimentos (el reporte no sería reproducible)."""
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT)
    dirty = subprocess.run(["git", "status", "--porcelain", "odd_worlds", "experiments"],
                           capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return r.stdout.strip() + ("-dirty" if dirty else "")


def write(name: str, data: dict, markdown: str, command: str | None = None) -> None:
    REPORTS.mkdir(exist_ok=True)
    data = {**catalog_info(), "code_commit": commit(), **data}
    (REPORTS / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    command = command or f"python -m experiments.{name}"
    header = (f"_Generado por `{command}` · catálogo del "
              f"{data['catalog_downloaded_utc'][:10]} ({data['catalog_rows']} planetas) · "
              f"código en {data['code_commit']}_\n\n")
    (REPORTS / f"{name}.md").write_text(header + markdown, encoding="utf-8")
    print(f"→ reports/{name}.json y reports/{name}.md")
