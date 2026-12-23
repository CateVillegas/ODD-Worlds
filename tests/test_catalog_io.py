"""El catálogo se encuentra desde cualquier directorio y se lee una sola vez."""

import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_rutas_no_dependen_del_directorio_de_trabajo(tmp_path):
    code = (
        "from odd_worlds.catalog import fetch, anomaly; from odd_worlds.kb import search, build;"
        "assert fetch.CATALOG.is_absolute() and search.KB.is_absolute() and build.KB.is_absolute()"
    )
    env = {"PYTHONPATH": str(ROOT), "SYSTEMROOT": "C:\\Windows"}
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr[-500:]


def test_el_catalogo_se_lee_una_sola_vez(monkeypatch, tmp_path):
    from odd_worlds.catalog import fetch

    csv = tmp_path / "c.csv"
    pd.DataFrame({"pl_name": ["a"]}).to_csv(csv, index=False)
    monkeypatch.setattr(fetch, "CATALOG", csv)
    fetch.load_catalog.cache_clear()

    lecturas = []
    real = pd.read_csv
    monkeypatch.setattr(pd, "read_csv", lambda *a, **k: lecturas.append(1) or real(*a, **k))
    fetch.load_catalog()
    fetch.load_catalog()
    fetch.load_catalog.cache_clear()
    assert len(lecturas) == 1
