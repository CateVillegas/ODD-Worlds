"""ORBIT habla con una sola voz en todo lo que redacta.

El tono no se puede testear sin un modelo (va a los evals y a la lectura a
mano). Lo determinista es qué recibe el modelo: que cada prompt de
redacción lleve el personaje y sus reglas, y que el informe tenga los datos
para interpretar y no solo para enumerar.
"""

import json

import pandas as pd

from odd_worlds.agent import graph


def _redaccion(prompts):
    """Los prompts que piden redactar (no el router ni las traducciones)."""
    return [p for p in prompts if "clasificador de intenciones" not in p and "Traducí esta pregunta" not in p]


def test_todo_lo_que_se_redacta_lleva_la_voz_de_orbit(catalog, fake_llm, monkeypatch):
    from langgraph.checkpoint.memory import InMemorySaver

    g = graph.build_graph(checkpointer=InMemorySaver())
    cfg = {"configurable": {"thread_id": "t"}}
    fake_llm.intent = "knowledge"
    g.invoke({"question": "qué es el TSM", "trace": []}, cfg)
    fake_llm.intent, fake_llm.filters = "analysis", json.dumps({"conditions": []})
    g.invoke({"question": "buscame raros", "trace": []}, cfg)
    g.invoke({"question": "contame del primero", "trace": []}, cfg)  # el fake lo rutea a followup
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps({"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    g.invoke({"question": "los más fríos", "trace": []}, cfg)

    escritos = _redaccion(fake_llm.prompts)
    assert len(escritos) == 4  # explain, report, followup, explore_report
    for p in escritos:
        assert "Sos ORBIT" in p
        assert "Solo hablás de exoplanetas" in p
        assert "Nunca escribas nombres de columnas" in p


def test_el_informe_sabe_cuantos_del_top_ya_mira_el_jwst(catalog, fake_llm):
    # Sin este dato, "0 para observar" se lee como un fracaso; con él, ORBIT
    # puede decir que los mejores del grupo ya los está mirando el JWST.
    fake_llm.filters = json.dumps({"conditions": []})
    graph.build_graph().invoke({"question": "buscame raros", "trace": []})
    assert "Del top 10, ya tienen observaciones del JWST aprobadas:" in fake_llm.prompts[-1]


def test_el_informe_y_la_exploracion_traen_contexto_de_la_kb(catalog, fake_llm, monkeypatch):
    monkeypatch.setattr(graph, "kb_search", lambda q, k=5: pd.DataFrame(
        [{"source": "nasa", "section": "Frío", "url": "https://science.nasa.gov/x", "text": "Mundos helados."}]))
    fake_llm.filters = json.dumps({"conditions": []})
    graph.build_graph().invoke({"question": "buscame raros", "trace": []})
    assert "<fragmento_externo" in fake_llm.prompts[-1] and "Mundos helados." in fake_llm.prompts[-1]
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps({"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    graph.build_graph().invoke({"question": "los más fríos", "trace": []})
    assert "Mundos helados." in fake_llm.prompts[-1]


def test_la_exploracion_busca_la_definicion_de_la_columna_ordenada(catalog, fake_llm, monkeypatch):
    # "El más frío tiene 1 K" necesita la aclaración de qué mide la
    # temperatura de equilibrio (solo el calor que recibe de su estrella).
    # Esa definición está en la documentación de columnas de la KB; con la
    # pregunta sola, la búsqueda no la traía.
    consultas = []
    monkeypatch.setattr(graph, "kb_search", lambda q, k=5: consultas.append(q) or pd.DataFrame(
        columns=["source", "section", "url", "text"]))
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps({"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    graph.build_graph().invoke({"question": "los más fríos", "trace": []})
    assert any("pl_eqt" in q for q in consultas)


def test_cada_fila_de_la_lista_dice_como_se_descubrio(catalog, fake_llm):
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps({"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    graph.build_graph().invoke({"question": "los más fríos", "trace": []})
    assert "descubierto por tránsito" in fake_llm.prompts[-1] or "descubierto por velocidad radial" in fake_llm.prompts[-1]


def test_orbit_solo_ofrece_lo_que_sabe_hacer_y_escribe_como_en_argentina():
    from odd_worlds.agent.prompts import PERSONA

    # Si sugiere "ordenar por tiempo asignado del JWST" y eso no existe, la
    # siguiente pregunta falla. La lista sale de las columnas reales.
    for label, _unit in graph.COL_TEXT.values():
        assert label in PERSONA, label
    assert "coma decimal" in PERSONA
