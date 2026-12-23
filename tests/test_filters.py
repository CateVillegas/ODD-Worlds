"""Filtros: el JSON del LLM nunca entra al catálogo sin validar."""

import json

import pytest

from odd_worlds.agent.graph import build_graph


def _ask(fake_llm, conditions):
    fake_llm.filters = json.dumps({"conditions": conditions})
    return build_graph().invoke({"question": "buscame planetas", "trace": []})


def test_valor_numerico_como_texto_se_convierte(catalog, fake_llm):
    r = _ask(fake_llm, [{"column": "pl_eqt", "low": "1000"}])
    assert r["subset_size"] == int((catalog.pl_eqt >= 1000).sum())


def test_intervalo_y_categoria(catalog, fake_llm):
    r = _ask(fake_llm, [{"column": "pl_rade", "low": 1, "high": 3},
                        {"column": "discoverymethod", "equals": "Transit"}])
    esperado = catalog[(catalog.pl_rade.between(1, 3)) & (catalog.discoverymethod == "Transit")]
    assert r["subset_size"] == len(esperado)


def test_validacion_rechaza_lo_que_no_tiene_sentido():
    from pydantic import ValidationError
    from odd_worlds.catalog.filters import FilterSpec

    malos = [
        [{"column": "pl_inventada", "low": 1}],                  # columna que no existe
        [{"column": "pl_rade"}],                                 # numérica sin límites
        [{"column": "pl_rade", "low": 5, "high": 1}],            # intervalo vacío
        [{"column": "pl_rade", "equals": "grande"}],             # igualdad en numérica
        [{"column": "discoverymethod", "low": 3}],               # rango en categórica
        [{"column": "discoverymethod", "equals": "Telepatía"}],  # método inexistente
        [{"column": "pl_eqt", "low": "caliente"}],               # texto no numérico
    ]
    for conds in malos:
        with pytest.raises(ValidationError):
            FilterSpec.model_validate({"conditions": conds})
