"""¿Desde cuántos planetas el score de rareza es confiable?

    python -m experiments.min_subset

El grafo no puntúa subconjuntos de menos de MIN_SUBSET planetas. Para ver
si ese piso es razonable se mide cuánto se parece el ranking que arma
Isolation Forest con n planetas al ranking que armaría con muchos datos
de la misma población:

  1. Se entrena un modelo de referencia con toda la población.
  2. Para cada n, 30 veces: se toman n planetas al azar, se entrena un
     modelo solo con ellos y se compara su ranking contra el de la
     referencia sobre esos mismos n planetas.
  3. Métricas: correlación de Spearman y superposición del top 10%
     (mínimo 3 planetas).

Una versión anterior medía la fracción de planetas con score min-max > 0,5:
esa fracción baja al crecer n aunque el ranking sea igual de bueno (con más
puntos aparecen extremos más extremos y el máximo se estira), así que no
medía confiabilidad.

Se usan dos poblaciones: el catálogo completo y una filtrada (planetas
chicos, R ≤ 4), porque en producción el modelo corre sobre subconjuntos.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr

from experiments._io import write
from odd_worlds.agent.graph import MIN_SUBSET
from odd_worlds.catalog.anomaly import N_ESTIMATORS, prepare_features, score_anomalies
from odd_worlds.catalog.fetch import complete_catalog

SIZES = [20, 30, 50, 75, 100, 150, 200, 300, 500]
REPS = 30
REFERENCE_TREES = 2000


def curve(df, label: str) -> list[dict]:
    X = prepare_features(df).to_numpy()
    ref = score_anomalies(prepare_features(df), REFERENCE_TREES, random_state=0)
    rng = np.random.default_rng(0)
    rows = []
    for n in SIZES:
        rhos, overlaps = [], []
        k = max(3, round(0.1 * n))
        for rep in range(REPS):
            idx = rng.choice(len(df), size=n, replace=False)
            sub = prepare_features(df.iloc[idx])
            s = score_anomalies(sub, N_ESTIMATORS, random_state=rep)
            rhos.append(spearmanr(s, ref[idx]).statistic)
            top_sub = set(np.argsort(-s)[:k])
            top_ref = set(np.argsort(-ref[idx])[:k])
            overlaps.append(len(top_sub & top_ref) / k)
        row = {
            "population": label, "n": n, "k": k,
            "spearman_median": round(float(np.median(rhos)), 2),
            "spearman_p10": round(float(np.percentile(rhos, 10)), 2),
            "top_overlap_median": round(float(np.median(overlaps)), 2),
            "top_overlap_p10": round(float(np.percentile(overlaps, 10)), 2),
        }
        print(row)
        rows.append(row)
    return rows


def main():
    full = complete_catalog()
    small = full[full["pl_rade"] <= 4]
    rows = curve(full, f"catálogo completo ({len(full)})") + curve(small, f"R ≤ 4 ({len(small)})")

    md = ["# Tamaño mínimo del subconjunto\n",
          f"{REPS} submuestras por tamaño · modelo de {N_ESTIMATORS} árboles · referencia de "
          f"{REFERENCE_TREES} árboles sobre toda la población · umbral actual del grafo: {MIN_SUBSET}.\n",
          "p10 = el peor 10% de las submuestras.\n",
          "| población | n | Spearman (mediana / p10) | top 10% compartido (mediana / p10) |",
          "|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['population']} | {r['n']} | {r['spearman_median']} / {r['spearman_p10']} | "
                  f"{r['top_overlap_median']} / {r['top_overlap_p10']} (k={r['k']}) |")
    write("min_subset", {"reps": REPS, "reference_trees": REFERENCE_TREES,
                         "current_min_subset": MIN_SUBSET, "rows": rows}, "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
