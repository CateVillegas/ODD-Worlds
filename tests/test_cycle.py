"""El ciclo query ⇄ relax: nunca puntúa con datos insuficientes y siempre termina."""

import json

from odd_worlds.agent.graph import MIN_SUBSET, build_graph


def _ask(fake_llm, conditions):
    fake_llm.filters = json.dumps({"conditions": conditions})
    return build_graph().invoke({"question": "buscame planetas", "trace": []})


def test_con_pocos_planetas_no_se_puntua(catalog, fake_llm):
    # 5 planetas por imagen directa en el catálogo sintético: no alcanza.
    r = _ask(fake_llm, [{"column": "discoverymethod", "equals": "Imaging"}])
    assert r["subset_size"] < MIN_SUBSET
    assert not any(s.startswith(("score", "report")) for s in r["trace"])
    assert r["results"] == []
    assert str(r["subset_size"]) in r["answer"] and str(MIN_SUBSET) in r["answer"]


def test_cero_planetas_no_crashea(catalog, fake_llm):
    r = _ask(fake_llm, [{"column": "pl_rade", "low": 1000}])
    assert r["subset_size"] == 0
    assert "insufficient" in r["trace"][-1]


def test_insuficiente_no_gasta_llamadas_de_redaccion(catalog, fake_llm):
    _ask(fake_llm, [{"column": "discoverymethod", "equals": "Imaging"}])
    # router + filtros; la respuesta de datos insuficientes es una plantilla.
    assert len(fake_llm.prompts) == 2
