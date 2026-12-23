"""Datos reales para las maquetas de diseño (docs/diseno/*.html).

    python -m docs.diseno.muestra

Corre el mismo pipeline que el grafo, sin LLM, para una pregunta fija
("planetas rocosos": radio ≤ 1,6 radios terrestres), y escribe muestra.js
con los resultados y la población. Las maquetas lo cargan con un <script>
para funcionar abriendo el archivo, sin servidor.
"""

import json
from pathlib import Path

from api import _population
from odd_worlds.agent.graph import observability, score
from odd_worlds.catalog.fetch import complete_catalog
from odd_worlds.catalog.filters import apply_filters

FILTERS = [{"column": "pl_rade", "low": None, "high": 1.6, "equals": None}]

if __name__ == "__main__":
    # Los mismos nodos que corre el grafo, sin los que llaman al LLM.
    subset = apply_filters(complete_catalog(), FILTERS)
    state = {"filters": FILTERS, "trace": []}
    state |= score(state)
    state |= observability(state)
    data = {"question": "¿Qué planetas rocosos son raros y se podrían observar?",
            "filters": FILTERS, "subset_size": len(subset), "relaxed": [],
            "results": state["results"], "suspects": state["suspects"],
            "recommendations": state["recommendations"], "population": _population()}
    out = Path(__file__).with_name("muestra.js")
    out.write_text("window.MUESTRA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"{len(subset)} planetas analizados, {len(state['recommendations'])} recomendados → {out}")
