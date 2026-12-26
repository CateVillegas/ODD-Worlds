"""Router: el LLM clasifica, pero qué pasa después lo decide el código."""

from odd_worlds.agent.graph import after_route, build_graph


def _run(question="buscame algo"):
    return build_graph().invoke({"question": question, "trace": []})


def test_confianza_baja_repregunta(catalog, fake_llm):
    fake_llm.intent, fake_llm.confidence = "analysis", 0.3
    r = _run()
    assert "ask_user → repreguntando" in r["trace"]
    assert not any(s.startswith("parse_filters") for s in r["trace"])


def test_respuesta_invalida_del_router_repregunta(catalog, fake_llm, monkeypatch):
    # Un intent que no existe no se "adivina" buscando palabras en el texto.
    fake_llm.intent = "astrologia"
    r = _run()
    assert r["intent"] == "ask_user"


def test_after_route_es_una_tabla_determinista():
    casos = {"greeting": "greeting", "knowledge": "kb_search", "analysis": "parse_filters",
             "explore": "parse_query", "followup": "followup", "off_topic": "off_topic",
             "ask_user": "ask_user"}
    for intent, nodo in casos.items():
        assert after_route({"intent": intent, "confidence": 0.9}) == nodo
    assert after_route({"intent": "analysis", "confidence": 0.2}) == "ask_user"


def test_fuera_de_tema_no_redacta_nada(catalog, fake_llm):
    # ORBIT solo habla de exoplanetas, del catálogo y de lo que calcula. Lo
    # demás se rechaza con una plantilla: no se le da al modelo la chance de
    # contestar "solo esta vez", y no gasta crédito.
    fake_llm.intent = "off_topic"
    r = _run("pasame una receta de empanadas")
    assert r["trace"][-1].startswith("off_topic")
    assert len(fake_llm.prompts) == 1  # solo el router
    assert "exoplanetas" in r["answer"]


def test_el_saludo_usa_el_tamano_real_del_catalogo(catalog, fake_llm):
    # Antes decía "más de 6.000" escrito a mano: un número que no sale del repo.
    fake_llm.intent = "greeting"
    r = _run("hola")
    assert "ORBIT" in r["answer"] and f"{len(catalog)}" in r["answer"]
    assert "6.000" not in r["answer"]
