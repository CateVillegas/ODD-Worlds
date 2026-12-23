"""¿Cuántos árboles necesita Isolation Forest para que el top 20 sea estable?

    python -m experiments.stability

Para cada cantidad de árboles se entrena con 10 semillas independientes y
se mide la superposición del top 20:
  - entre semillas (¿dos corridas iguales salvo el azar coinciden?), y
  - contra una referencia de 5.000 árboles (¿se acerca al límite?).

La versión anterior usaba random_state=42 en todas las corridas: con la
misma semilla, los primeros 300 árboles de un bosque de 500 son idénticos
a un bosque de 300, así que "19/20 coinciden" comparaba una corrida
consigo misma.
"""

from __future__ import annotations

import itertools

import numpy as np

from experiments._io import write
from odd_worlds.catalog.anomaly import prepare_features, score_anomalies
from odd_worlds.catalog.fetch import complete_catalog

TREE_COUNTS = [50, 100, 300, 500, 1000]
SEEDS = list(range(10))
REFERENCE_TREES, REFERENCE_SEED = 5000, 12345
K = 20


def top_sets(X, names, n_estimators: int, seeds: list[int], k: int = K) -> list[set]:
    out = []
    for seed in seeds:
        s = score_anomalies(X, n_estimators=n_estimators, random_state=seed)
        out.append(set(names[np.argsort(-s)[:k]]))
    return out


def main():
    df = complete_catalog()
    X, names = prepare_features(df), df["pl_name"].to_numpy()
    ref = top_sets(X, names, REFERENCE_TREES, [REFERENCE_SEED])[0]

    rows = []
    for n in TREE_COUNTS:
        tops = top_sets(X, names, n, SEEDS)
        vs_ref = [len(t & ref) for t in tops]
        pairs = [len(a & b) for a, b in itertools.combinations(tops, 2)]
        rows.append({
            "n_estimators": n,
            "vs_reference_mean": round(float(np.mean(vs_ref)), 1),
            "vs_reference_min": min(vs_ref), "vs_reference_max": max(vs_ref),
            "between_seeds_mean": round(float(np.mean(pairs)), 1),
            "between_seeds_min": min(pairs), "between_seeds_max": max(pairs),
        })
        print(rows[-1])

    md = [f"# Estabilidad del top {K} según cantidad de árboles\n",
          f"{len(df)} planetas con las variables del modelo completas · {len(SEEDS)} semillas por fila · "
          f"referencia: {REFERENCE_TREES} árboles.\n",
          "| árboles | vs referencia (media, rango) | entre semillas (media, rango) |",
          "|---|---|---|"]
    for r in rows:
        md.append(f"| {r['n_estimators']} | {r['vs_reference_mean']}/{K} "
                  f"({r['vs_reference_min']}–{r['vs_reference_max']}) | "
                  f"{r['between_seeds_mean']}/{K} ({r['between_seeds_min']}–{r['between_seeds_max']}) |")
    write("stability", {"k": K, "seeds": SEEDS, "reference_trees": REFERENCE_TREES,
                        "n_planets": len(df), "rows": rows}, "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
