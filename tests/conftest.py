"""Fixtures compartidas: un catálogo sintético y un Gemini simulado.

Los tests nunca llaman a Gemini ni salen a internet. El catálogo sintético
tiene la misma forma que PSCompPars (mismas columnas), con valores
generados para que cada test controle cuántos planetas pasan un filtro.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest


def make_catalog(n: int = 400, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "pl_name": [f"Sint-{i} b" for i in range(n)],
        "hostname": [f"Sint-{i}" for i in range(n)],
        "discoverymethod": rng.choice(["Transit", "Radial Velocity"], size=n, p=[0.8, 0.2]),
        "disc_year": rng.integers(1995, 2026, size=n),
        "pl_orbper": 10 ** rng.normal(1.0, 0.6, n),
        "pl_rade": 10 ** rng.normal(0.4, 0.3, n),
        "pl_bmasse": 10 ** rng.normal(1.0, 0.7, n),
        "pl_dens": 10 ** rng.normal(0.4, 0.3, n),
        "pl_eqt": rng.normal(900, 300, n).clip(100),
        "pl_orbeccen": rng.uniform(0, 0.4, n),
        "pl_tsm": rng.uniform(1, 200, n),
        "pl_esm": rng.uniform(1, 50, n),
        "pl_controv_flag": 0,
        "st_teff": rng.normal(5500, 800, n),
        "st_rad": 1.0, "st_mass": 1.0, "sy_vmag": 10.0, "sy_kmag": 9.0,
    })
    for kind in ("tran", "e", "di", "pc"):
        df[f"pl_nobs_jwst_{kind}"] = 0
    df.loc[10:19, "pl_nobs_jwst_tran"] = 2   # algunos ya observados por JWST
    # Unos pocos por imagen directa: sirve para filtros categóricos raros.
    df.loc[: 4, "discoverymethod"] = "Imaging"
    for col in ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt", "pl_orbeccen"]:
        df[f"{col}err1"] = df[col].abs() * 0.05
        df[f"{col}err2"] = -df[col].abs() * 0.05
    return df


@pytest.fixture
def catalog(monkeypatch):
    """Reemplaza el catálogo real por el sintético en todo el paquete."""
    from odd_worlds.catalog import fetch

    df = make_catalog()
    fetch.load_catalog.cache_clear()
    monkeypatch.setattr(fetch, "load_catalog", lambda: df)
    return df


class FakeLLM:
    """Gemini simulado. Cada test fija qué devuelve el router y el parser
    de filtros; lo demás (redacción) devuelve un texto fijo y queda
    registrado para poder inspeccionar el prompt.
    """

    def __init__(self):
        self.intent = "analysis"
        self.confidence = 0.9
        self.filters = "{}"          # texto que "devuelve" el parser de filtros
        self.prompts: list[str] = []

    def _route_json(self, prompt: str) -> str:
        question = prompt.split("Último mensaje del usuario:")[-1]
        intent = "followup" if "primero" in question else self.intent
        return json.dumps({"intent": intent, "confidence": self.confidence})

    def call_text(self, prompt: str, max_tokens: int = 800) -> str:
        self.prompts.append(prompt)
        if "clasificador de intenciones" in prompt:
            return self._route_json(prompt)
        if "Traducí esta pregunta" in prompt:
            return self.filters
        return "RESPUESTA SIMULADA"

    def call_structured(self, prompt: str, schema, max_tokens: int = 400):
        from odd_worlds.agent.llm import LLMError

        raw = self.call_text(prompt)  # registra el prompt
        try:
            return schema.model_validate_json(raw)
        except Exception as e:
            raise LLMError("respuesta estructurada inválida") from e


@pytest.fixture
def fake_llm(monkeypatch):
    from odd_worlds.agent import llm

    fake = FakeLLM()
    monkeypatch.setattr(llm, "call_text", fake.call_text)
    monkeypatch.setattr(llm, "call_structured", fake.call_structured)
    return fake


@pytest.fixture(autouse=True)
def _kb_vacia(monkeypatch):
    """El informe y la exploración buscan contexto en la KB. En los tests no
    se carga el modelo de embeddings: la búsqueda devuelve nada, salvo que el
    test la reemplace por fragmentos propios."""
    from odd_worlds.agent import graph

    monkeypatch.setattr(graph, "kb_search", lambda q, k=5: pd.DataFrame(
        columns=["source", "section", "url", "text"]))
