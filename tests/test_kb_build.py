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
