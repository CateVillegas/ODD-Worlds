"""Si Gemini falla al redactar, el usuario igual recibe los números."""

import json

from odd_worlds.agent import graph, llm


def _falla(prompt, max_tokens=0):
    raise llm.LLMError("caído")


def test_informe_cae_a_plantilla_con_los_mismos_numeros(catalog, fake_llm, monkeypatch):
    fake_llm.filters = json.dumps({"conditions": []})
    # El router y los filtros andan; falla solo la redacción.
    monkeypatch.setattr(llm, "call_text", lambda p, max_tokens=0: (
        fake_llm.call_text(p) if ("clasificador" in p or "Traducí" in p) else _falla(p)))
    r = graph.build_graph().invoke({"question": "buscame raros", "trace": []})
    assert r["results"][0]["pl_name"] in r["answer"]
    assert "report → plantilla" in r["trace"][-1]


def test_explain_avisa_y_mantiene_fuentes(fake_llm, monkeypatch):
    import pandas as pd
    monkeypatch.setattr(graph, "kb_search", lambda q, k=5: pd.DataFrame(
        [{"source": "s", "section": "x", "url": "https://science.nasa.gov/x", "text": "t"}]))
    monkeypatch.setattr(llm, "call_text", lambda p, max_tokens=0: (
        fake_llm.call_text(p) if "clasificador" in p else _falla(p)))
    fake_llm.intent = "knowledge"
    r = graph.build_graph().invoke({"question": "q", "trace": []})
    assert "No pude redactar" in r["answer"] and "https://science.nasa.gov/x" in r["answer"]
