"""¿El estado de calidad de un planeta depende de la pregunta?

    python -m experiments.quality_by_query

"Sospechoso" incluye una incertidumbre mayor que media dispersión de la
población. Si la dispersión se mide dentro del subconjunto de la pregunta,
en un subconjunto angosto (rocosos: el radio varía poco) cualquier error
parece grande. Se compara contra medirla en el catálogo completo, y se mira
cuántos del top 20 de cada pregunta son sospechosos en cada caso.
"""

from __future__ import annotations

from experiments._io import write
from odd_worlds.catalog.anomaly import analyze
from odd_worlds.catalog.fetch import complete_catalog
from odd_worlds.catalog.filters import apply_filters, describe

QUERIES = {
    "todos": [],
    "rocosos": [{"column": "pl_rade", "low": None, "high": 1.6, "equals": None}],
    "gigantes": [{"column": "pl_rade", "low": 6.0, "high": None, "equals": None}],
    "tránsito": [{"column": "discoverymethod", "low": None, "high": None, "equals": "Transit"}],
    "velocidad radial": [{"column": "discoverymethod", "low": None, "high": None, "equals": "Radial Velocity"}],
}


def main():
    full = complete_catalog()
    rows = []
    for name, conds in QUERIES.items():
        sub = apply_filters(full, conds)
        own = analyze(sub)                    # dispersión del subconjunto
        ref = analyze(sub, reference=full)    # dispersión del catálogo
        rows.append({
            "pregunta": name, "filtro": describe(conds), "planetas": len(sub),
            "sospechosos_subconjunto": int((own.quality_status == "sospechoso").sum()),
            "sospechosos_catalogo": int((ref.quality_status == "sospechoso").sum()),
            "top20_sospechosos_subconjunto": int((own.head(20).quality_status == "sospechoso").sum()),
            "top20_sospechosos_catalogo": int((ref.head(20).quality_status == "sospechoso").sum()),
        })
        print(rows[-1])

    md = ["# Calidad según la pregunta\n",
          "Sospechosos medidos contra la dispersión del subconjunto vs. la del catálogo completo.\n",
          "| pregunta | filtro | planetas | sospechosos (subconjunto) | sospechosos (catálogo) "
          "| top 20 sospechosos (subconjunto) | top 20 sospechosos (catálogo) |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r['pregunta']} | {r['filtro']} | {r['planetas']} | {r['sospechosos_subconjunto']} "
           f"| {r['sospechosos_catalogo']} | {r['top20_sospechosos_subconjunto']} "
           f"| {r['top20_sospechosos_catalogo']} |" for r in rows]
    write("quality_by_query", {"rows": rows}, "\n".join(md) + "\n",
          command="python -m experiments.quality_by_query")


if __name__ == "__main__":
    main()
