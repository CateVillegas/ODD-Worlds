"""ORBIT recuerda la conversación.

Antes cada prompt veía solo la última pregunta: "¿y de esos, cuáles son
rocosos?" o "no entendí lo de σ" no tenían a qué referirse. Ahora los
últimos turnos (pregunta y respuesta resumida) entran al router, a los
traductores y a la redacción.
"""

import json

from langgraph.checkpoint.memory import InMemorySaver

from odd_worlds.agent.graph import HISTORY_TURNS, build_graph


def _thread():
    return build_graph(checkpointer=InMemorySaver()), {"configurable": {"thread_id": "t"}}


def test_el_segundo_turno_ve_el_primero(catalog, fake_llm):
    g, cfg = _thread()
    fake_llm.intent = "knowledge"
    g.invoke({"question": "qué es un júpiter caliente", "trace": []}, cfg)
    n = len(fake_llm.prompts)
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps({"conditions": [], "sort_by": "pl_eqt", "descending": True, "limit": 5})
    g.invoke({"question": "y cuáles son los más calientes", "trace": []}, cfg)
    nuevos = fake_llm.prompts[n:]
    assert len(nuevos) == 3  # router, traducción, redacción
    for p in nuevos:
        assert "qué es un júpiter caliente" in p
        assert "RESPUESTA SIMULADA" in p  # la respuesta anterior, resumida


def test_un_turno_solo_no_tiene_historia_que_mostrar(catalog, fake_llm):
    fake_llm.intent = "greeting"
    build_graph().invoke({"question": "hola", "trace": []})
    assert "Conversación hasta ahora" not in fake_llm.prompts[0]


def test_la_memoria_tiene_tope(catalog, fake_llm):
    # Cada turno suma tokens a cada llamada: se guardan los últimos, no todos.
    g, cfg = _thread()
    fake_llm.intent = "greeting"
    for i in range(HISTORY_TURNS + 3):
        r = g.invoke({"question": f"hola {i}", "trace": []}, cfg)
    assert len(r["history"]) == HISTORY_TURNS
    assert r["history"][-1]["q"] == f"hola {HISTORY_TURNS + 2}"
    assert all(len(t["a"]) <= 400 for t in r["history"])
