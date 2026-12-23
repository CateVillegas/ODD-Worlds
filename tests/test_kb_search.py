"""Búsqueda híbrida: piezas deterministas, sin cargar el modelo de embeddings."""

import numpy as np

from odd_worlds.kb import search


def test_rrf_no_premia_empates_en_cero():
    # 4 documentos: BM25 solo encontró el 2. Los demás empatan en 0 y no
    # deben recibir puntos de BM25 por su posición en el array.
    bm25 = np.array([0.0, 0.0, 3.0, 0.0])
    cos = np.array([0.1, 0.2, 0.3, 0.9])
    fused = search.fuse(bm25, cos)
    assert fused.argmax() in (2, 3)
    # Sin señal léxica, el orden lo decide solo el coseno.
    sin_bm25 = search.fuse(np.zeros(4), cos)
    assert list(np.argsort(-sin_bm25)) == list(np.argsort(-cos))


def test_tokenizer_saca_palabras_vacias_y_conserva_columnas():
    toks = search.tokenize("¿Qué es la excentricidad de pl_orbeccen en los planetas?")
    assert "pl_orbeccen" in toks and "excentricidad" in toks
    assert not {"qué", "es", "la", "de", "en", "los"} & set(toks)
    assert not {"the", "of", "and"} & set(search.tokenize("the mass of the planet and star"))


class _FakeModel:
    def encode(self, texts, normalize_embeddings=True):
        return np.array([[1.0, 0.0]])


def _fake_kb(monkeypatch, sections):
    import pandas as pd
    from rank_bm25 import BM25Okapi
    chunks = pd.DataFrame({"source": ["d"] * len(sections), "section": sections,
                           "text": [f"texto {i}" for i in range(len(sections))],
                           "url": "u", "kind": "concepto"})
    # Coseno decreciente en el orden de la lista.
    vectors = np.array([[1.0 - 0.1 * i, 0.0] for i in range(len(sections))])
    bm25 = BM25Okapi([search.tokenize(t) for t in chunks["text"]])
    monkeypatch.setattr(search, "load", lambda: (chunks, vectors, bm25, _FakeModel()))


def test_resultados_sin_secciones_repetidas(monkeypatch):
    _fake_kb(monkeypatch, ["A", "A", "A", "B", "C", "D", "E", "F"])
    hits = search.search("algo", k=5)
    assert list(hits["section"]) == ["A", "B", "C", "D", "E"]


def test_bm25_solo_usa_terminos_que_no_dependen_del_idioma():
    # Usuario en español, corpus en inglés: las palabras comunes no se
    # comparten entre idiomas y BM25 solo metía ruido. Identificadores,
    # nombres con números y columnas sí son iguales en los dos idiomas.
    q = "¿qué es pl_orbeccen y cómo es TRAPPIST-1 comparado con Kepler-16?"
    assert search.lexical_terms(q) == ["pl_orbeccen", "trappist-1", "kepler-16"]
    assert search.lexical_terms("planetas que se achicharran") == []
    assert "trappist-1" in search.tokenize("Explore TRAPPIST-1 system")


def test_en_ejecucion_el_modelo_se_carga_sin_internet(monkeypatch, tmp_path):
    import sys
    import types
    import pandas as pd

    llamadas = {}

    class FakeST:
        def __init__(self, name, **kwargs):
            llamadas.update(kwargs)

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=FakeST))
    pd.DataFrame({"text": ["hola mundo"]}).to_parquet(tmp_path / "chunks.parquet")
    np.save(tmp_path / "embeddings.npy", np.zeros((1, 2)))
    monkeypatch.setattr(search, "KB", tmp_path)
    search.load.cache_clear()
    try:
        search.load()
    finally:
        search.load.cache_clear()
    assert llamadas.get("local_files_only") is True
