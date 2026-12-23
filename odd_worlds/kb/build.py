"""Construye la base de conocimiento. Se corre UNA vez (o cuando cambien los docs).

    python -m odd_worlds.kb.build

Deja tres cosas en data/kb/:
    raw/*.txt        el texto crudo de cada fuente (para que puedas leerlo vos)
    chunks.parquet   los fragmentos con sus metadatos
    embeddings.npy   la matriz de vectores, una fila por fragmento

Dos estrategias de corte distintas, porque hay dos formas de documento:
  - prosa   -> cortar por sección, con el título repetido arriba
  - columnas-> un fragmento por columna, sin cortar
"""

from __future__ import annotations

import io
import re
from odd_worlds.paths import DATA

import numpy as np
import pandas as pd
import requests
import trafilatura

KB = DATA / "kb"
RAW = KB / "raw"

# El modelo de embeddings. 384 dimensiones, corre local y sin internet.
# MULTILINGÜE a propósito: las fuentes están en inglés y las preguntas en español,
# así que los dos idiomas tienen que caer cerca en el mismo espacio vectorial.
# Se baja solo la primera vez a ~/.cache/huggingface (~450 MB).
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Documentos de prosa. Poné acá las URLs que verificaste vos.
PROSE_SOURCES = {
    "nasa_exoplanets_overview": "https://science.nasa.gov/exoplanets/",
    "nasa_what_is_an_exoplanet": "https://science.nasa.gov/exoplanets/facts/",
    "nasa_planet_types": "https://science.nasa.gov/exoplanets/planet-types/",
    "nasa_gas_giant": "https://science.nasa.gov/exoplanets/gas-giant/",
    "nasa_super_earth": "https://science.nasa.gov/exoplanets/super-earth/",
    "nasa_strange_new_worlds": "https://science.nasa.gov/exoplanets/immersive/strange-new-worlds/",
    "nasa_is_earth_an_oddball": "https://science.nasa.gov/universe/exoplanets/is-earth-an-oddball/",
}

# Documento de columnas: es una tabla HTML, se parsea distinto.
COLUMNS_SOURCE = "https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html"

# Tamaño de los fragmentos, en TOKENS del modelo de embeddings y no en
# palabras: el modelo solo mira los primeros 128 tokens de cada texto (su
# max_seq_length) y descarta el resto sin avisar. Con 400 palabras, un
# fragmento largo quedaba representado solo por su título y su comienzo.
MAX_TOKENS = 128
OVERLAP_WORDS = 15   # palabras repetidas entre fragmentos consecutivos de una sección
MIN_WORDS = 20       # fragmentos más cortos no aportan (salvo que sean la sección entera)


# ─────────────────────────────────────────────────────────────
# 1. Descarga
# ─────────────────────────────────────────────────────────────

def download(name: str, url: str) -> str:
    """Baja una página y extrae el texto principal en markdown.

    Se cachea en raw/. Si el archivo existe, no vuelve a pedir nada:
    así podés reconstruir la KB sin internet.
    """
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{name}.md"
    if path.exists():
        return path.read_text(encoding="utf-8")

    resp = requests.get(url, timeout=60, headers={"User-Agent": "odd-worlds/0.2"})
    # Sin esto, una página de error (403, 404) se extraía y quedaba en la KB.
    resp.raise_for_status()
    html = resp.text
    # output_format="markdown" incluye los encabezados, que necesitamos para cortar por sección.
    text = trafilatura.extract(html, output_format="markdown") or ""
    if not text.strip():
        raise RuntimeError(f"no se pudo extraer texto de {url}. Copialo a mano a {path}")

    path.write_text(text, encoding="utf-8")
    print(f"  bajado {name} ({len(text.split())} palabras)")
    return text


# ─────────────────────────────────────────────────────────────
# 2. Corte de prosa: por sección, no por caracteres
# ─────────────────────────────────────────────────────────────

def chunk_prose(text: str, source: str, url: str, count_tokens=None,
                max_tokens: int = MAX_TOKENS) -> list[dict]:
    """Corta por encabezado markdown. Si una sección no entra en max_tokens,
    la parte en pedazos con solapamiento. El título del documento y el de la
    sección se repiten arriba de cada fragmento.

    Por qué: un fragmento que dice "orbitan tan cerca que la temperatura llega
    a miles de grados" es inútil si no dice arriba "Tipos - Júpiter calientes".
    Eso ayuda a la búsqueda semántica Y a la de palabras clave.

    count_tokens: cuenta tokens como el modelo de embeddings (incluidos los
    especiales). Se inyecta para poder testear sin cargar el modelo.
    """
    count_tokens = count_tokens or (lambda t: len(t.split()) * 2)  # cota conservadora
    doc_title = source.replace("_", " ")
    chunks: list[dict] = []
    section = "Introducción"
    buffer: list[str] = []

    def flush():
        """Cierra la sección actual y la parte en pedazos que entren en el modelo."""
        if not buffer:
            return
        header = f"{doc_title} — {section}\n\n"
        words = " ".join(buffer).split()
        i = 0
        while i < len(words):
            # Agrega palabras mientras el fragmento completo entre en max_tokens.
            j = i + 1
            while j < len(words) and count_tokens(header + " ".join(words[i:j + 1])) <= max_tokens:
                j += 1
            piece = words[i:j]
            if len(piece) >= MIN_WORDS or (i == 0 and j == len(words)):
                chunks.append({
                    "text": header + " ".join(piece),
                    "source": source,
                    "url": url,
                    "section": section,
                    "kind": "concepto",
                })
            if j >= len(words):
                break
            i = max(j - OVERLAP_WORDS, i + 1)
        buffer.clear()

    for line in text.splitlines():
        if re.match(r"^#{1,4}\s+", line):    # es un encabezado
            flush()
            section = re.sub(r"^#{1,4}\s+", "", line).strip()
        else:
            if line.strip():
                buffer.append(line.strip())
    flush()
    return chunks


# ─────────────────────────────────────────────────────────────
# 3. Corte de columnas: un fragmento por columna
# ─────────────────────────────────────────────────────────────

def download_columns(url: str) -> str:
    """El HTML de la documentación de columnas, cacheado en raw/columns.html.

    Antes se leía directo de la URL en cada construcción: no quedaba copia
    de lo que entró a la KB y reconstruirla exigía internet.
    """
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / "columns.html"
    if path.exists():
        return path.read_text(encoding="utf-8")
    resp = requests.get(url, timeout=60, headers={"User-Agent": "odd-worlds/0.2"})
    resp.raise_for_status()
    path.write_text(resp.text, encoding="utf-8")
    print(f"  bajada la documentación de columnas → {path}")
    return resp.text


def chunk_columns(url: str) -> list[dict]:
    """Cada definición de columna ya es una unidad completa y corta.
    Cortarla por tamaño sería romperla. Un fragmento por fila de la tabla.
    """
    # La página trae 14 tablas (planeta, estrella, sistema, flags, JWST…)
    # con la misma estructura. Antes se tomaba solo la más larga y quedaban
    # afuera columnas que el sistema usa: pl_controv_flag, st_teff,
    # discoverymethod, pl_nobs_jwst_*.
    chunks = []
    for table in pd.read_html(io.StringIO(download_columns(url))):
        table.columns = [str(c).strip().lower() for c in table.columns]
        name_col = next((c for c in table.columns if "column" in c), None)
        desc_col = next((c for c in table.columns if "desc" in c), None)
        if name_col is None or desc_col is None:
            continue
        label_col = next((c for c in table.columns if "label" in c), None)
        for _, row in table.iterrows():
            # "†" en la tabla marca columnas con algo particular; no es parte del nombre.
            col_name = str(row[name_col]).replace("†", "").strip()
            desc = str(row[desc_col]).strip()
            if not col_name or col_name.lower() == "nan" or len(desc) < 10:
                continue
            # La etiqueta legible ("Planet Radius [Earth Radius]") trae unidades
            # y el nombre en lenguaje natural: ayuda a la búsqueda semántica.
            label = str(row[label_col]).strip() if label_col else ""
            label = f" — {label}" if label and label.lower() != "nan" else ""
            chunks.append({
                "text": f"Columna del catálogo: {col_name}{label}\n\n{desc}",
                "source": "nasa_archive_columns",
                "url": url,
                "section": col_name,
                "kind": "columna",
            })
    return chunks


# ─────────────────────────────────────────────────────────────
# 4. Nota propia
# ─────────────────────────────────────────────────────────────

def chunk_own_notes(count_tokens=None, max_tokens: int = MAX_TOKENS) -> list[dict]:
    """Tu documento: qué considera raro este sistema. Escribilo en
    data/kb/raw/rareza.md antes de correr esto.
    """
    path = RAW / "rareza.md"
    if not path.exists():
        print("  ojo: falta data/kb/raw/rareza.md (tu definición de 'raro')")
        return []
    return chunk_prose(path.read_text(encoding="utf-8"), "definicion_de_rareza", "local",
                       count_tokens, max_tokens)


# ─────────────────────────────────────────────────────────────
# 5. Embeddings
# ─────────────────────────────────────────────────────────────

def build():
    # Import diferido: torch tarda en cargar y solo hace falta acá.
    from sentence_transformers import SentenceTransformer

    KB.mkdir(parents=True, exist_ok=True)
    # El modelo se carga primero: su tokenizer decide dónde cortar.
    # La primera vez lo baja (~450 MB); después corre sin internet.
    model = SentenceTransformer(EMBED_MODEL)
    limit = model.max_seq_length

    def count_tokens(text: str) -> int:
        return len(model.tokenizer(text)["input_ids"])

    all_chunks: list[dict] = []
    print("prosa:")
    for name, url in PROSE_SOURCES.items():
        all_chunks += chunk_prose(download(name, url), name, url, count_tokens, limit)

    print("columnas:")
    cols = chunk_columns(COLUMNS_SOURCE)
    print(f"  {len(cols)} definiciones")
    all_chunks += cols

    print("notas propias:")
    all_chunks += chunk_own_notes(count_tokens, limit)

    df = pd.DataFrame(all_chunks)
    print(f"\ntotal: {len(df)} fragmentos")
    print(df.groupby(["kind"]).size())
    too_long = sum(count_tokens(t) > limit for t in df["text"])
    print(f"fragmentos que el modelo truncaría (> {limit} tokens): {too_long}")

    print("\ncalculando embeddings…")
    # normalize_embeddings=True hace que la similitud coseno sea un simple
    # producto punto, que es más rápido y evita normalizar después.
    vectors = model.encode(
        df["text"].tolist(),
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True,
    )

    df.to_parquet(KB / "chunks.parquet", index=False)
    np.save(KB / "embeddings.npy", vectors)
    print(f"\nlisto: {vectors.shape[0]} vectores de {vectors.shape[1]} dimensiones")


if __name__ == "__main__":
    build()