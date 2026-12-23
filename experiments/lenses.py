"""Qué devuelve el grafo con "cada planeta se compara solo en lo que se midió".

    python -m experiments.lenses

Corre los nodos score y observability (los mismos del grafo, sin LLM) sobre
cuatro preguntas típicas y reporta:
  - cuántos planetas se compararon en cada grupo de variables,
  - de qué grupo vienen los 20 primeros y por qué variables son raros,
  - cuántas recomendaciones tienen la masa medida (listas para proponer).
"""

from __future__ import annotations

from collections import Counter

from experiments._io import write
from odd_worlds.agent import graph

QUERIES = {
    "todo el catálogo": [],
    "rocosos (R ≤ 1,6)": [{"column": "pl_rade", "high": 1.6}],
    "gigantes (R ≥ 6)": [{"column": "pl_rade", "low": 6}],
    "velocidad radial": [{"column": "discoverymethod", "equals": "Radial Velocity"}],
}


def run_query(filters: list[dict]) -> dict:
    state = {"filters": filters, "trace": []}
    state.update(graph.score(state))
    state.update(graph.observability(state))
    top = state["results"][:20]
    return {
        "comparable": state["comparable"],
        "top20_lens": dict(Counter(r["compared_on"] for r in top)),
        "top20_status": dict(Counter(r["quality_status"] for r in top)),
        "top5": [{"pl_name": r["pl_name"], "compared_on": r["compared_on"],
                  "anomaly_type": r["anomaly_type"]} for r in top[:5]],
        "recommendations": [{"pl_name": r["pl_name"], "mass_ready": r["mass_ready"]}
                            for r in state["recommendations"]],
    }


def main():
    rows = {name: run_query(f) for name, f in QUERIES.items()}
    md = ["# Cada planeta comparado solo en lo que se midió\n",
          "Grupos: **completo** (las 5 variables), **sin_masa** (masa calculada por el archivo: "
          "período, radio y temperatura), **sin_radio** (radio calculado: período, masa y temperatura). "
          "Score = percentil de rareza entre los comparables.\n",
          "| pregunta | comparados por grupo | top 20 por grupo | recomendados listos / total |",
          "|---|---|---|---|"]
    for name, r in rows.items():
        ready = sum(x["mass_ready"] for x in r["recommendations"])
        md.append(f"| {name} | {r['comparable']} | {r['top20_lens']} | {ready} / {len(r['recommendations'])} |")
    md.append("")
    for name, r in rows.items():
        md.append(f"**{name}**, primeros 5: " + "; ".join(
            f"{t['pl_name']} ({t['compared_on']}, {t['anomaly_type']})" for t in r["top5"]) + ".\n")
    write("lenses", {"queries": rows}, "\n".join(md))


if __name__ == "__main__":
    main()
