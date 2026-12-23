"""Lo que el informe le pasa al LLM tiene que ser exacto: el LLM no aporta datos."""

import json

import numpy as np

from odd_worlds.agent.graph import build_graph
from odd_worlds.catalog import fetch


def test_denominador_es_el_de_planetas_completos(catalog, fake_llm, monkeypatch):
    incompleto = catalog.copy()
    incompleto.loc[incompleto.index[:50], "pl_eqt"] = np.nan
    monkeypatch.setattr(fetch, "load_catalog", lambda: incompleto)

    fake_llm.filters = json.dumps({"conditions": []})
    build_graph().invoke({"question": "buscame raros", "trace": []})
    prompt = fake_llm.prompts[-1]
    assert "Planetas analizados: 350 (de 350 con las variables del modelo completas; 400 en el catálogo)" in prompt
