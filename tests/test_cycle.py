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
    # Arranca en 0; relax amplía el radio pero el método deja a lo sumo 5.
    r = _ask(fake_llm, [{"column": "pl_rade", "low": 1000},
                        {"column": "discoverymethod", "equals": "Imaging"}])
    assert any(s.startswith("query → 0 planetas") for s in r["trace"])
    assert "insufficient" in r["trace"][-1]


def test_insuficiente_no_gasta_llamadas_de_redaccion(catalog, fake_llm):
    _ask(fake_llm, [{"column": "discoverymethod", "equals": "Imaging"}])
    # router + filtros; la respuesta de datos insuficientes es una plantilla.
    assert len(fake_llm.prompts) == 2


def test_relax_amplia_intervalos_y_llega_al_minimo(catalog, fake_llm):
    mediana = float(catalog.pl_rade.median())
    r = _ask(fake_llm, [{"column": "pl_rade", "low": mediana, "high": mediana * 1.0001}])
    assert r["subset_size"] >= MIN_SUBSET
    assert any(s.startswith("score") for s in r["trace"])
    # Se informa el valor viejo y el nuevo, no solo "aflojado".
    assert r["relaxed"] and "→" in r["relaxed"][0]


def test_filtro_solo_categorico_no_gasta_intentos(catalog, fake_llm):
    r = _ask(fake_llm, [{"column": "discoverymethod", "equals": "Imaging"}])
    assert not any(s.startswith("relax") for s in r["trace"])


def test_relax_step_mueve_diez_percentiles():
    import numpy as np
    import pandas as pd
    from odd_worlds.catalog.filters import relax_step

    df = pd.DataFrame({"pl_rade": np.arange(1, 101, dtype=float),
                       "pl_eqt": np.arange(1, 101, dtype=float)})
    conds = [{"column": "pl_rade", "low": None, "high": 20.0, "equals": None},
             {"column": "pl_eqt", "low": 50.0, "high": None, "equals": None}]
    nuevo, nota = relax_step(df, conds)
    # pl_rade es el cuello de botella (deja 20 de 100); se mueve a ~percentil 30.
    assert nuevo[0]["high"] == np.quantile(df.pl_rade, 0.30)
    assert nuevo[1] == conds[1]
    assert "pl_rade" in nota


def test_relax_step_quita_el_limite_al_llegar_al_extremo():
    import numpy as np
    import pandas as pd
    from odd_worlds.catalog.filters import relax_step

    df = pd.DataFrame({"pl_rade": np.arange(1, 101, dtype=float)})
    nuevo, nota = relax_step(df, [{"column": "pl_rade", "low": None, "high": 95.0, "equals": None}])
    assert nuevo == []
    assert "sin límite" in nota


def test_entre_50_y_100_planetas_no_se_puntua(catalog, fake_llm):
    # reports/min_subset.md: con 50 planetas la mediana del top 10% compartido
    # con la referencia es 0.6; con 100, 0.8. Por debajo de 100 el tope del
    # ranking, que es lo que ve el usuario, todavía es inestable.
    r = _ask(fake_llm, [{"column": "discoverymethod", "equals": "Radial Velocity"}])
    assert 50 <= r["subset_size"] < 100
    assert not any(s.startswith("score") for s in r["trace"])
    assert "insufficient" in r["trace"][-1]
