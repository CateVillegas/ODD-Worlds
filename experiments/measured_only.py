"""¿Los valores calculados por el archivo cambian qué planetas medidos parecen raros?

    python -m experiments.measured_only

En el catálogo, a 2875 planetas el archivo les completó la masa con una
relación masa-radio, y a 1146 el radio. Esos puntos no son mediciones: caen
sobre la curva de una fórmula. El modelo los usa igual para aprender qué es
"lo normal". La pregunta es si eso deforma el ranking de los planetas que sí
tienen masa y radio medidos.

Diseño:
  A. Modelo entrenado con todos los planetas (lo que hace hoy el grafo).
  B. Modelo entrenado solo con los planetas de masa y radio medidos.
  C. Control: modelos entrenados con subconjuntos AL AZAR del mismo tamaño
     que B, sacados de todo el catálogo. Separa el efecto "entrené con menos
     planetas" del efecto "entrené sin valores calculados".
En los tres se puntúan los MISMOS planetas (los medidos) y se compara el
top 20 de esos planetas contra el de A. También se mide el ruido de semilla
(A contra A con otra semilla) como piso.

Predicción, escrita antes de correrlo (commit anterior al reporte):
  - B se parece a A bastante menos que C: superposición del top 20 de
    ~10/20 para B contra ~15/20 para C.
  - Por qué: los 2875 con masa calculada son casi todos chicos y caen sobre
    la curva de la fórmula. Llenan esa zona y hacen que un planeta chico
    medido parezca común. Sin ellos (B), la población de entrenamiento queda
    dominada por gigantes (los que tienen masa medida), así que en B entran
    al top planetas chicos medidos y salen gigantes calientes.
Si C se parece a A tanto como B, la predicción está mal y los valores
calculados no importan para el ranking de los medidos.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from experiments._io import write
from odd_worlds.catalog.anomaly import N_ESTIMATORS, prepare_features, provenance
from odd_worlds.catalog.fetch import complete_catalog

TOP = 20
REPS = 10


def scores_on(train: pd.DataFrame, target: pd.DataFrame, seed: int) -> np.ndarray:
    """Entrena con train y puntúa target. Más alto = más raro."""
    model = IsolationForest(n_estimators=N_ESTIMATORS, random_state=seed)
    model.fit(prepare_features(train))
    return -model.decision_function(prepare_features(target))


def top(target: pd.DataFrame, s: np.ndarray) -> set:
    return set(target["pl_name"].to_numpy()[np.argsort(-s)[:TOP]])


def small_share(target: pd.DataFrame, names: set) -> float:
    """Fracción del top que son planetas chicos (R ≤ 4 radios terrestres)."""
    sub = target[target["pl_name"].isin(names)]
    return float((sub["pl_rade"] <= 4).mean())


def main():
    full = complete_catalog()
    prov = provenance(full)
    measured_mask = (prov["mass_source"] == "medida") & ~prov["radius_calculated"]
    measured = full[measured_mask]
    n = len(measured)
    print(f"{len(full)} planetas, {n} con masa y radio medidos")

    top_a = top(measured, scores_on(full, measured, seed=0))
    seed_noise = [len(top_a & top(measured, scores_on(full, measured, seed=s))) for s in range(1, REPS + 1)]
    b = [len(top_a & top(measured, scores_on(measured, measured, seed=s))) for s in range(REPS)]
    rng = np.random.default_rng(0)
    c = []
    for s in range(REPS):
        idx = rng.choice(len(full), size=n, replace=False)
        c.append(len(top_a & top(measured, scores_on(full.iloc[idx], measured, seed=s))))

    top_b = top(measured, scores_on(measured, measured, seed=0))
    left, entered = sorted(top_a - top_b), sorted(top_b - top_a)
    rows = [
        {"comparación": "A con otra semilla (ruido)", "media": np.mean(seed_noise), "min": min(seed_noise), "max": max(seed_noise)},
        {"comparación": "C: al azar, mismo tamaño", "media": np.mean(c), "min": min(c), "max": max(c)},
        {"comparación": "B: solo medidos", "media": np.mean(b), "min": min(b), "max": max(b)},
    ]
    for r in rows:
        print(r)
    share = {"A": small_share(measured, top_a), "B": small_share(measured, top_b)}
    print("chicos en el top:", share)

    md = ["# ¿Los valores calculados deforman el ranking de los medidos?\n",
          f"Se puntúan los {n} planetas con masa y radio medidos. Top {TOP} comparado contra el del "
          f"modelo entrenado con todo el catálogo ({len(full)}). {REPS} repeticiones por fila, "
          f"{N_ESTIMATORS} árboles.\n",
          f"| comparación | top {TOP} compartido con A (media, rango) |", "|---|---|"]
    for r in rows:
        md.append(f"| {r['comparación']} | {r['media']:.1f}/{TOP} ({r['min']}–{r['max']}) |")
    md += ["", f"Planetas chicos (R ≤ 4) en el top {TOP}: A {share['A']:.0%}, B {share['B']:.0%}.", "",
           "Salen del top al entrenar solo con medidos: " + ", ".join(left) + ".", "",
           "Entran: " + ", ".join(entered) + "."]
    write("measured_only", {"n_measured": n, "n_catalog": len(full), "top": TOP, "reps": REPS,
                            "rows": [{**r, "media": round(float(r["media"]), 2)} for r in rows],
                            "small_share": share, "left": left, "entered": entered},
          "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
