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


def test_informe_y_seguimiento_conocen_a_los_sospechosos(catalog, fake_llm):
    # Si el informe no los menciona, quedan apartados en silencio; si el
    # seguimiento no los ve, "¿y los que descartaste?" no tiene respuesta.
    catalog.loc[[0], "pl_dens"] = 100.0
    nombre = catalog.loc[0, "pl_name"]
    fake_llm.filters = json.dumps({"conditions": []})
    g = build_graph()
    g.invoke({"question": "buscame raros", "trace": []})
    prompt = fake_llm.prompts[-1]
    assert nombre in prompt and "densidad físicamente imposible" in prompt

    from langgraph.checkpoint.memory import InMemorySaver
    g = build_graph(checkpointer=InMemorySaver())
    cfg = {"configurable": {"thread_id": "t"}}
    g.invoke({"question": "buscame raros", "trace": []}, cfg)
    fake_llm.intent = "followup"
    g.invoke({"question": "¿y los que descartaste?", "trace": []}, cfg)
    assert nombre in fake_llm.prompts[-1]


def test_los_sospechosos_se_cuentan_todos_aunque_se_muestren_diez(catalog, fake_llm):
    # Se guardan los 10 más raros para mostrarlos, pero el informe y la
    # interfaz decían "10 apartados" cuando eran 39: contaban la lista
    # recortada en vez del total.
    from odd_worlds.agent.graph import MAX_SUSPECTS

    catalog.loc[catalog.index[:MAX_SUSPECTS + 5], "pl_controv_flag"] = 1
    fake_llm.filters = json.dumps({"conditions": []})
    r = build_graph().invoke({"question": "buscame raros", "trace": []})
    assert len(r["suspects"]) == MAX_SUSPECTS
    assert r["n_suspects"] == MAX_SUSPECTS + 5
    assert f"Sospechosos apartados: {MAX_SUSPECTS + 5} en total" in fake_llm.prompts[-1]
