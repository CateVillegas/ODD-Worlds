"""Construcción de la KB: piezas deterministas (sin red ni modelo)."""

from odd_worlds.kb import build


def _words(text: str) -> int:
    # Tokenizador de juguete: 1 token por palabra + 2 especiales.
    return len(text.split()) + 2


def test_ningun_fragmento_supera_el_limite_del_modelo():
    texto = "# Título\n\n" + " ".join(f"palabra{i}" for i in range(500))
    chunks = build.chunk_prose(texto, "doc_prueba", "u", count_tokens=_words, max_tokens=60)
    assert len(chunks) > 1
    assert all(_words(c["text"]) <= 60 for c in chunks)
    # Cada fragmento conserva el encabezado de documento y sección.
    assert all(c["text"].startswith("doc prueba — Título") for c in chunks)


def test_los_fragmentos_se_solapan():
    texto = "# S\n\n" + " ".join(f"w{i}" for i in range(200))
    a, b = build.chunk_prose(texto, "d", "u", count_tokens=_words, max_tokens=60)[:2]
    assert set(a["text"].split()[-5:]) & set(b["text"].split())


class _Resp:
    def __init__(self, status, text):
        self.status_code, self.text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def test_descarga_con_error_http_no_se_guarda(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "RAW", tmp_path)
    monkeypatch.setattr(build.requests, "get", lambda *a, **k: _Resp(404, "<html>Not found</html>"))
    import pytest
    with pytest.raises(RuntimeError):
        build.download("x", "https://science.nasa.gov/x")
    assert not (tmp_path / "x.md").exists()


def test_tabla_de_columnas_se_cachea_en_raw(tmp_path, monkeypatch):
    html = ("<table><tr><th>Column</th><th>Description</th></tr>"
            "<tr><td>pl_rade</td><td>Planet radius in Earth radii</td></tr></table>")
    llamadas = []
    monkeypatch.setattr(build, "RAW", tmp_path)
    monkeypatch.setattr(build.requests, "get", lambda *a, **k: llamadas.append(1) or _Resp(200, html))
    build.chunk_columns(build.COLUMNS_SOURCE)
    build.chunk_columns(build.COLUMNS_SOURCE)
    assert len(llamadas) == 1 and (tmp_path / "columns.html").exists()


def test_se_leen_todas_las_tablas_de_columnas(tmp_path, monkeypatch):
    head = "<tr><th>Database Column Name</th><th>Table Label</th><th>Description</th></tr>"
    html = (f"<table>{head}<tr><td>pl_controv_flag</td><td>Controversial Flag</td>"
            f"<td>Flag indicating whether the confirmation status has been questioned</td></tr></table>"
            f"<table>{head}<tr><td>pl_rade</td><td>Planet Radius [Earth Radius]</td>"
            f"<td>Length of a line segment from the center of the planet to its surface</td></tr>"
            f"<tr><td>pl_dens</td><td>Planet Density [g/cm**3]</td><td>Amount of mass per unit of volume</td></tr></table>")
    monkeypatch.setattr(build, "RAW", tmp_path)
    (tmp_path / "columns.html").write_text(html, encoding="utf-8")
    chunks = build.chunk_columns(build.COLUMNS_SOURCE)
    assert [c["section"] for c in chunks] == ["pl_controv_flag", "pl_rade", "pl_dens"]
    assert "Planet Radius [Earth Radius]" in chunks[1]["text"]
