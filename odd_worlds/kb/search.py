"""Búsqueda híbrida sobre la KB: palabras clave + significado, fusionados.

    python kb_search.py "que es un jupiter caliente"
    python kb_search.py "pl_orbeccen"

Por qué híbrida, que es lo que vas a defender:
  - Solo semántica falla con términos exactos y raros: `pl_orbeccen` no se
    "parece" a nada, hay que encontrarlo literal.
  - Solo palabras clave falla cuando la persona no sabe el término:
    "planetas que se achicharran" no comparte una sola palabra con
    "Júpiter caliente".
  - Las dos juntas cubren los dos casos.
"""

from __future__ import annotations

import re
import sys
from functools import lru_cache
from odd_worlds.paths import DATA

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi

KB = DATA / "kb"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


# Palabras vacías en español e inglés. Sin esto, BM25 con una pregunta en
# español sobre un corpus mayormente en inglés solo coincidía en "la", "de",
# "los", "planetas"…: el único documento en español (rareza.md) ganaba
# cualquier consulta. Lista corta a propósito: solo palabras funcionales.
STOPWORDS = set("""
a al algo como con cual cuales cuál cuáles de del donde dónde el ella en entre es esa ese eso
esta este esto está están fue ha hay la las le lo los más mas me mi muy no o para pero por
que qué se sea ser si sí sin sobre son su sus también te tiene tienen un una uno unos unas y ya
a an and are as at be been but by can do does for from has have how in into is it its of on
or so than that the their them there these they this to was we were what when where which
who why will with you your
""".split())


def tokenize(text: str) -> list[str]:
    """Tokenizador para BM25: minúsculas, sin palabras vacías. Guiones bajos
    y guiones internos se conservan para que `pl_orbeccen` o `TRAPPIST-1`
    queden como un token entero.
    """
    tokens = re.findall(r"[a-z0-9áéíóúüñ_]+(?:-[a-z0-9]+)*", text.lower())
    return [t for t in tokens if t not in STOPWORDS]


def lexical_terms(query: str) -> list[str]:
    """Los términos de la consulta que BM25 puede aprovechar.

    El usuario pregunta en español y el corpus está casi todo en inglés:
    las palabras comunes no se comparten entre idiomas, y BM25 con ellas
    solo coincidía con el único documento en español (medido en
    experiments/retrieval.py: la fusión con BM25 completo rendía menos que
    la búsqueda semántica sola). Lo que sí es igual en los dos idiomas son
    los identificadores: nombres de columna (pl_orbeccen) y nombres con
    números (TRAPPIST-1, Kepler-16, HD 189733). Para eso existe BM25 acá;
    el resto lo resuelve la búsqueda semántica.
    """
    return [t for t in tokenize(query) if "_" in t or any(c.isdigit() for c in t)]


RRF_K = 60  # valor estándar del paper original (Cormack et al., 2009)


def _rrf(scores: np.ndarray, only_positive: bool = False) -> np.ndarray:
    """1 / (k + puesto). Con only_positive, los documentos con score 0 no
    suman nada: para BM25 un 0 significa "no comparte ningún término", y
    ordenar empates en cero por su posición en el array regalaba puntos a
    documentos al azar (en la práctica, a los primeros del archivo)."""
    order = np.argsort(-scores, kind="stable")
    ranks = np.empty_like(order)
    ranks[order] = np.arange(len(scores))
    out = 1.0 / (RRF_K + ranks + 1)
    if only_positive:
        out[scores <= 0] = 0.0
    return out


def fuse(bm25_scores: np.ndarray, cosine_scores: np.ndarray) -> np.ndarray:
    """Reciprocal Rank Fusion de las dos señales."""
    return _rrf(bm25_scores, only_positive=True) + _rrf(cosine_scores)


@lru_cache(maxsize=1)
def load():
    """Carga todo en memoria una vez. 300 fragmentos entran sin problema,
    por eso no hace falta ninguna base de datos vectorial.
    """
    # Import diferido: sentence-transformers trae torch y tarda en cargar.
    # Solo lo paga quien de verdad busca en la KB.
    from sentence_transformers import SentenceTransformer

    chunks = pd.read_parquet(KB / "chunks.parquet")
    vectors = np.load(KB / "embeddings.npy")
    bm25 = BM25Okapi([tokenize(t) for t in chunks["text"]])
    # local_files_only: el sistema en ejecución no sale a internet. El modelo
    # se baja una sola vez al construir la KB (python -m odd_worlds.kb.build).
    try:
        model = SentenceTransformer(EMBED_MODEL, local_files_only=True)
    except OSError as e:
        raise RuntimeError("falta el modelo de embeddings en el caché local: "
                           "corré python -m odd_worlds.kb.build una vez") from e
    return chunks, vectors, bm25, model


def search(query: str, k: int = 5, kind: str | None = None) -> pd.DataFrame:
    """Devuelve los k fragmentos más relevantes.

    kind: si querés filtrar por tipo ('concepto' o 'columna'). Por ejemplo,
    si la pregunta menciona un nombre de columna, buscar solo entre columnas.
    """
    chunks, vectors, bm25, model = load()

    # ── señal 1: términos exactos ──────────────────────────────
    # BM25 da un puntaje por documento según qué tan raros y frecuentes son
    # los términos compartidos; solo con identificadores (ver lexical_terms).
    terms = lexical_terms(query)
    bm25_scores = bm25.get_scores(terms) if terms else np.zeros(len(chunks))

    # ── señal 2: significado ───────────────────────────────────
    # Convierte la pregunta en un vector y lo compara contra todos.
    # Como los vectores están normalizados, el producto punto ES el coseno.
    q_vec = model.encode([query], normalize_embeddings=True)[0]
    cosine_scores = vectors @ q_vec

    # ── fusión: Reciprocal Rank Fusion ─────────────────────────
    # No se pueden sumar los puntajes directamente: BM25 puede dar 14.7 y el
    # coseno 0.62, están en escalas distintas. RRF ignora el valor y usa la
    # POSICIÓN en cada ranking (ver fuse).
    fused = fuse(bm25_scores, cosine_scores)

    out = chunks.copy()
    out["score"] = fused
    out["bm25"] = bm25_scores
    out["cosine"] = cosine_scores

    if kind:
        out = out[out["kind"] == kind]

    # Un resultado por sección: con fragmentos chicos, una sección larga
    # aportaba varios pedazos casi iguales y ocupaba el top entero. Al LLM le
    # sirve más ver k secciones distintas (se queda el mejor pedazo de cada una).
    out = out.sort_values("score", ascending=False, kind="stable")
    return out.drop_duplicates(subset=["source", "section"]).head(k)


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "que es un jupiter caliente"
    hits = search(q)
    print(f"\nconsulta: {q}\n")
    for _, row in hits.iterrows():
        print(f"[{row['kind']}] {row['source']} — {row['section']}")
        print(f"  rrf={row['score']:.4f}  bm25={row['bm25']:.2f}  cos={row['cosine']:.3f}")
        print(f"  {row['text'][:200].replace(chr(10), ' ')}…\n")