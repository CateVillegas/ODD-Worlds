"""Capa de acceso a Gemini, con un cliente falso (sin red)."""

import types as pytypes

import pytest

from odd_worlds.agent import llm


class _FakeModels:
    def __init__(self, finish="STOP", text="hola"):
        self.finish, self.text, self.configs = finish, text, []

    def generate_content(self, model, contents, config):
        self.configs.append(config)
        cand = pytypes.SimpleNamespace(finish_reason=pytypes.SimpleNamespace(name=self.finish))
        return pytypes.SimpleNamespace(text=self.text, candidates=[cand])


def _client(monkeypatch, **kw):
    models = _FakeModels(**kw)
    monkeypatch.setattr(llm, "get_client", lambda: pytypes.SimpleNamespace(models=models))
    return models


def test_respuesta_cortada_es_un_error(monkeypatch):
    # Medido con el modelo real: con max_output_tokens=400, el razonamiento
    # consumía 383 tokens y la respuesta salía cortada a mitad de frase.
    _client(monkeypatch, finish="MAX_TOKENS", text="Un Júpiter caliente es un planeta")
    with pytest.raises(llm.LLMError, match="cortada"):
        llm.call_text("x")


def test_razonamiento_minimo_en_todas_las_llamadas(monkeypatch):
    from google.genai import types
    m = _client(monkeypatch, text='{"intent": "greeting", "confidence": 0.9}')
    llm.call_text("x")
    from odd_worlds.agent.graph import RouterOutput
    llm.call_structured("x", RouterOutput)
    assert all(c.thinking_config.thinking_level == types.ThinkingLevel.MINIMAL for c in m.configs)
