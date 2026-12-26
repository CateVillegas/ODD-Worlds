"""Explorar el catálogo: ordenar, listar y contar, aunque no sea lo más raro.

"¿Cuáles son los planetas más fríos?" pide un ranking. Antes el único camino
era filtrar y buscar los raros dentro del grupo, y eso respondía otra
pregunta. Explorar es pandas puro: el modelo solo traduce la pregunta y
redacta con lo que devuelve la consulta.
"""

import json

import numpy as np

from odd_worlds.agent.graph import after_route, build_graph
from odd_worlds.catalog.explore import explore


def test_ordena_descarta_vacios_cuenta_y_corta():
    import pandas as pd

    df = pd.DataFrame({"pl_name": list("abcde"), "pl_eqt": [300.0, np.nan, 50.0, 900.0, 120.0]})
    top, total = explore(df, [], sort_by="pl_eqt", descending=False, limit=2)
    assert list(top["pl_name"]) == ["c", "e"]
    assert total == 4  # el que no tiene temperatura no entra en un ranking de temperatura


def test_filtra_y_ordena_juntos():
    import pandas as pd

    df = pd.DataFrame({"pl_name": list("abcd"), "pl_rade": [1.0, 1.2, 8.0, 1.5],
                       "pl_eqt": [400.0, 200.0, 100.0, 300.0]})
    top, total = explore(df, [{"column": "pl_rade", "high": 1.6}], sort_by="pl_eqt",
                         descending=False, limit=10)
    assert list(top["pl_name"]) == ["b", "d", "a"] and total == 3


def test_after_route_manda_explorar_a_su_camino():
    assert after_route({"intent": "explore", "confidence": 0.9}) == "parse_query"


def _ask(fake_llm, spec, question="cuáles son los planetas más fríos"):
    fake_llm.intent = "explore"
    fake_llm.filters = json.dumps(spec)
    return build_graph().invoke({"question": question, "trace": []})


def test_explorar_usa_el_catalogo_entero_y_no_puntua(catalog, fake_llm):
    # Al más frío le falta la masa: no entra al modelo de rareza, pero sí es
    # la respuesta correcta a "el más frío".
    catalog.loc[7, "pl_eqt"] = 20.0
    catalog.loc[7, "pl_bmasse"] = np.nan
    r = _ask(fake_llm, {"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    assert r["listing"][0]["pl_name"] == catalog.loc[7, "pl_name"]
    assert r["explore"]["total"] == int(catalog["pl_eqt"].notna().sum())
    assert not any(s.startswith(("score", "query")) for s in r["trace"])
    assert "explore_report → respuesta generada" in r["trace"][-1]


def test_cada_fila_dice_si_es_rara_dudosa_o_ya_mirada(catalog, fake_llm):
    r = _ask(fake_llm, {"conditions": [], "sort_by": "pl_eqt", "descending": True, "limit": 50})
    rows = r["listing"]
    assert all("anomaly_score" in x and "quality_status" in x and "jwst_obs" in x for x in rows)
    # La rareza es la del catálogo completo (la misma de la portada), no la del grupo.
    assert any(x["anomaly_score"] is not None for x in rows)


def test_el_prompt_lleva_la_lista_con_el_valor_ordenado(catalog, fake_llm):
    r = _ask(fake_llm, {"conditions": [], "sort_by": "pl_eqt", "descending": False, "limit": 5})
    prompt = fake_llm.prompts[-1]
    primero = r["listing"][0]
    assert primero["pl_name"] in prompt and f"{primero['pl_eqt']:.0f} K" in prompt


def test_sin_resultados_responde_con_plantilla_sin_redactar(catalog, fake_llm):
    r = _ask(fake_llm, {"conditions": [{"column": "pl_rade", "low": 5000}], "sort_by": None,
                        "descending": True, "limit": 10})
    assert r["listing"] == [] and "Ningún planeta" in r["answer"]
    assert len(fake_llm.prompts) == 2  # router + traducción; nada más


def test_consulta_ilegible_pide_reformular(catalog, fake_llm):
    fake_llm.intent = "explore"
    fake_llm.filters = "esto no es json"
    r = build_graph().invoke({"question": "x", "trace": []})
    assert "cant_filter" in r["trace"][-1]


def test_la_lista_dice_explicitamente_quien_no_llega_a_raro():
    # Con "percentil 97" a secas, ORBIT dijo que dos planetas "se destacan
    # por su rareza" mientras la pantalla mostraba 0 raros (el corte es 98).
    from odd_worlds.agent.graph import _format_listing

    rows = [{"pl_name": "A b", "anomaly_score": 0.97, "quality_status": "ok", "jwst_obs": 0},
            {"pl_name": "B b", "anomaly_score": 0.99, "quality_status": "ok", "jwst_obs": 0}]
    txt = _format_listing(rows, None)
    assert "A b" in txt and "no es raro" in txt.split("\n")[0]
    assert "es raro" in txt.split("\n")[1] and "no es raro" not in txt.split("\n")[1]
