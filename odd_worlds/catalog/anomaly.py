"""Detección de anomalías sobre el catálogo de exoplanetas.

    python -m odd_worlds.catalog.anomaly

Lee el snapshot del catálogo (data/catalog/pscomppars.csv), descarta
planetas con variables incompletas, aplica Isolation Forest y muestra el
top con score, atribución por variable y estado de calidad.

Dos decisiones clave que hay que poder defender:

1. Se aplica log a período, radio, masa y densidad, NO StandardScaler.
   Isolation Forest corta al azar dentro del rango de cada variable.
   Una transformación lineal (restar media, dividir por desvío) no
   cambia el resultado: los mismos puntos quedan del mismo lado del
   corte. Lo que sí importa es la forma de la distribución: si el
   período va de 0,1 a 100.000 días, casi todo está amontonado abajo
   y los cortes al azar caen en la zona vacía. Con log, el rango se
   reparte y los cortes son más útiles.

2. El score y la atribución son dos pasos distintos. El score viene
   del modelo mirando las 6 variables juntas (puede detectar rarezas
   de combinación). La atribución es posterior: z-score robusto por
   variable, calculado sobre la MISMA matriz que ve el modelo (con log).
   Si se calculara en escala cruda, una variable con cola larga haría
   "extremo" a medio catálogo y la explicación no correspondería al score.
   Cuando el score es alto pero ningún z-score individual es extremo, la
   rareza está en la combinación.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from odd_worlds.catalog.fetch import CATALOG

# Las 6 variables del modelo, en el mismo orden que en rareza.md.
FEATURES = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt", "pl_orbeccen"]

# Variables a las que se les aplica log: las que tienen distribución
# muy sesgada (rango de varios órdenes de magnitud).
LOG_COLS = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens"]

# Umbral de z-score para considerar una variable "extrema".
Z_THRESHOLD = 3.0

# Factor de consistencia de la MAD con el desvío estándar de una normal
# (1 / Φ⁻¹(3/4)).
MAD_TO_SIGMA = 1.4826

# Validado con test de estabilidad: con 300 el top 20 coincide 19/20
# con 500. Con 100 todavía se mueven 2 planetas.
N_ESTIMATORS = 300


def load_and_clean() -> pd.DataFrame:
    """Carga el catálogo y descarta planetas sin las 6 variables completas."""
    df = pd.read_csv(CATALOG)
    before = len(df)
    df = df.dropna(subset=FEATURES).copy()
    print(f"catálogo: {before} planetas, {len(df)} con las 6 variables completas")
    return df


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica log donde la distribución lo necesita.

    No se usa StandardScaler: Isolation Forest corta al azar dentro
    del rango de cada variable, así que una transformación lineal
    no cambia el ranking. Lo que importa es la forma.
    """
    X = df[FEATURES].copy()
    for col in LOG_COLS:
        # clip en un mínimo pequeño para evitar log(0)
        X[col] = np.log10(X[col].clip(lower=1e-6))
    return X


def score_anomalies(X: pd.DataFrame, n_estimators: int = N_ESTIMATORS,
                    random_state: int = 42) -> np.ndarray:
    """Corre Isolation Forest y devuelve un score entre 0 y 1.

    sklearn devuelve decision_function donde más negativo = más anómalo.
    Lo invertimos y normalizamos a [0, 1] para que sea más intuitivo:
    1 = máxima rareza, 0 = completamente típico.
    """
    # contamination=0.02: solo desplaza el umbral de la etiqueta binaria,
    # el ranking por score no cambia. El producto usa el ranking.
    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=0.02,
        random_state=random_state,
    )
    model.fit(X)
    raw = model.decision_function(X)
    # Invertir (más negativo → más raro → score más alto) y normalizar a [0, 1]
    score = (raw.max() - raw) / (raw.max() - raw.min())
    return score


def robust_sigma(X: pd.DataFrame) -> pd.Series:
    """Dispersión robusta por variable (MAD escalada; desvío si la MAD es 0)."""
    out = {}
    for col in FEATURES:
        mad = MAD_TO_SIGMA * (X[col] - X[col].median()).abs().median()
        out[col] = mad if mad > 0 else X[col].std()
    return pd.Series(out)


def attribute(X: pd.DataFrame) -> pd.DataFrame:
    """Z-score robusto por variable: cuántas dispersiones se aleja de la mediana.

    Recibe la matriz ya transformada (prepare_features), la misma del modelo.

    Usa mediana y MAD (median absolute deviation) en vez de media y desvío
    porque son robustos a outliers — justamente lo que estamos buscando.
    """
    X = X[FEATURES]
    sigma = robust_sigma(X)
    zscores = pd.DataFrame(index=X.index)
    for col in FEATURES:
        zscores[f"z_{col}"] = ((X[col] - X[col].median()) / sigma[col]).abs()

    return zscores


def analyze(df: pd.DataFrame, n_estimators: int = N_ESTIMATORS,
            random_state: int = 42) -> pd.DataFrame:
    """El pipeline completo sobre un subconjunto, en un solo lugar.

    Lo usan el grafo, el CLI y los experimentos: antes cada uno repetía los
    pasos y la atribución terminó calculándose en otra escala que el score.
    Devuelve una copia ordenada de más a menos raro.
    """
    df = df.copy()
    X = prepare_features(df)
    df["anomaly_score"] = score_anomalies(X, n_estimators, random_state)
    z = attribute(X)
    df = pd.concat([df, z], axis=1)
    z_cols = z.columns.tolist()
    df["anomaly_type"] = df.apply(lambda row: top_two_drivers(row, z_cols), axis=1)
    df = pd.concat([df, flag_quality(df, X)], axis=1)
    return df.sort_values("anomaly_score", ascending=False)


def top_two_drivers(row: pd.Series, z_cols: list[str]) -> str:
    """Las dos variables con mayor desvío absoluto.

    Si ninguna supera el umbral, la rareza está en la combinación
    de parámetros — el caso más interesante.
    """
    sorted_z = sorted(z_cols, key=lambda c: row[c], reverse=True)
    max_z = row[sorted_z[0]]
    if max_z < Z_THRESHOLD:
        return "combinación"
    top = [c.replace("z_", "") for c in sorted_z[:2]]
    return ", ".join(top)


# Una incertidumbre de medición mayor que media dispersión de la población
# (en la escala del modelo) hace que no se sepa dónde cae el planeta en la
# distribución: su intervalo de ±2 errores cubre ±1σ de la población.
UNCERTAINTY_FRACTION = 0.5

# Densidades sin material conocido a escala planetaria.
DENSITY_RANGE = (0.01, 30.0)


def _model_space_error(df: pd.DataFrame, col: str) -> pd.Series:
    """Error de medición expresado en la escala que ve el modelo.

    Antes se usaba error relativo (err/valor > 50%), que explota cuando el
    valor es cercano a cero (excentricidad) y no tiene relación con lo que
    el modelo considera "lejos".
    """
    err = np.fmax(df[f"{col}err1"].abs(), df[f"{col}err2"].abs())
    if col in LOG_COLS:
        return np.log10(1 + err / df[col].abs().clip(lower=1e-6))
    return err


def flag_quality(df: pd.DataFrame, X: pd.DataFrame) -> pd.DataFrame:
    """Estado de calidad de cada planeta. Marca, no descarta.

    Cuatro estados, en orden de gravedad (se reporta el más grave):
    - "sospechoso": confirmación cuestionada (pl_controv_flag), densidad
      físicamente imposible, o incertidumbre mayor que media dispersión.
    - "valor calculado": la masa o el radio los completó el archivo con una
      relación masa-radio; no son dos mediciones independientes.
    - "sin error reportado": alguna variable no trae incertidumbre. Antes
      contaba como limpio porque NaN > umbral da False.
    - "ok": medido, con errores reportados y razonables.
    """
    sigma = robust_sigma(X)
    suspect = [[] for _ in range(len(df))]
    missing = [[] for _ in range(len(df))]

    def add(lists, mask, text):
        for i in np.flatnonzero(np.asarray(mask)):
            lists[i].append(text)

    if "pl_controv_flag" in df.columns:
        add(suspect, df["pl_controv_flag"] == 1, "confirmación cuestionada")
    lo, hi = DENSITY_RANGE
    add(suspect, (df["pl_dens"] > hi) | (df["pl_dens"] < lo), "densidad físicamente imposible")
    for col in FEATURES:
        if f"{col}err1" not in df.columns:
            add(missing, np.ones(len(df), bool), col)
            continue
        e = _model_space_error(df, col)
        add(missing, e.isna(), col)
        add(suspect, e > UNCERTAINTY_FRACTION * sigma[col], f"incertidumbre alta en {col}")

    prov = provenance(df)
    calculated = (prov["mass_source"] == "calculada") | prov["radius_calculated"]

    status, notes = [], []
    for i in range(len(df)):
        if suspect[i]:
            status.append("sospechoso")
            notes.append("; ".join(suspect[i]))
        elif calculated.iloc[i]:
            status.append("valor calculado")
            what = "masa" if prov["mass_source"].iloc[i] == "calculada" else "radio"
            notes.append(f"{what} calculada por el archivo (relación masa-radio)")
        elif missing[i]:
            status.append("sin error reportado")
            notes.append("sin error en " + ", ".join(missing[i]))
        else:
            status.append("ok")
            notes.append("")
    return pd.DataFrame({"quality_status": status, "quality_flag": notes}, index=df.index)


CALCULATED = "CALCULATED_VALUE"


def provenance(df: pd.DataFrame) -> pd.DataFrame:
    """De dónde sale la masa y si el radio es medido.

    mass_source:
      - "medida": masa real (pl_bmassprov = Mass, o Msini corregida por inclinación)
      - "msini": masa mínima (velocidad radial sin inclinación conocida)
      - "calculada": el archivo la completó con la relación masa-radio
    radius_calculated: el radio lo completó el archivo (típico en planetas
    de velocidad radial, que no transitan).

    Importa para el modelo: en un planeta con masa calculada, masa y radio no
    son dos mediciones independientes sino una sola pasada por una fórmula,
    así que su "rareza" en el plano masa-radio dice más de la fórmula que
    del planeta.
    """
    mass_ref = df.get("pl_bmasse_ref", pd.Series(index=df.index, dtype="string"))
    prov = df.get("pl_bmassprov", pd.Series(index=df.index, dtype="string"))
    calc = (mass_ref == CALCULATED) | (prov == "M-R relationship")
    source = pd.Series("medida", index=df.index)
    source[prov == "Msini"] = "msini"
    source[calc] = "calculada"
    radius_ref = df.get("pl_rade_ref", pd.Series(index=df.index, dtype="string"))
    return pd.DataFrame({
        "mass_source": source,
        "radius_calculated": (radius_ref == CALCULATED).to_numpy(),
    }, index=df.index)


def run(n_estimators: int = N_ESTIMATORS, top_n: int = 20):
    df = load_and_clean()
    print(f"\ncorriendo Isolation Forest ({n_estimators} árboles)…")
    ranked = analyze(df, n_estimators)

    print(f"\n── top {top_n} más anómalos ──\n")
    for i, (_, row) in enumerate(ranked.head(top_n).iterrows(), 1):
        flag = f"  ⚠ {row['quality_flag']}" if row["quality_flag"] else ""
        print(f"{i:2d}. {row['pl_name']}{flag}")
        print(f"    score={row['anomaly_score']:.3f}  tipo={row['anomaly_type']}")
        print(f"    P={row['pl_orbper']:.1f}d  R={row['pl_rade']:.1f}Re  "
              f"M={row['pl_bmasse']:.1f}Me  ρ={row['pl_dens']:.2f}  "
              f"Teq={row['pl_eqt']:.0f}K  e={row['pl_orbeccen']:.2f}")
        print()
    return ranked


def stability_test(top_n: int = 20):
    """Compara el top N con distintas cantidades de árboles.

    Si el top se mantiene estable entre 100 y 300, no hace falta más.
    Corre rápido: Isolation Forest sobre 5.000 filas tarda milisegundos.
    """
    df = load_and_clean()
    X = prepare_features(df)

    tree_counts = [50, 100, 300, 500]
    tops: dict[int, set[str]] = {}

    for n in tree_counts:
        scores = score_anomalies(X, n_estimators=n)
        df_tmp = df.copy()
        df_tmp["anomaly_score"] = scores
        top_names = set(df_tmp.nlargest(top_n, "anomaly_score")["pl_name"])
        tops[n] = top_names

    print(f"\n── estabilidad del top {top_n} ──\n")
    print(f"{'árboles':>10s}  {'coinciden con 500':>20s}  {'planetas que cambian'}")
    for n in tree_counts:
        shared = len(tops[n] & tops[500])
        diff = tops[n] - tops[500]
        diff_str = ", ".join(sorted(diff)[:3])
        if len(diff) > 3:
            diff_str += f" (+{len(diff)-3} más)"
        print(f"{n:>10d}  {shared:>20d}/{top_n}  {diff_str if diff else '—'}")


if __name__ == "__main__":
    import sys
    if "--stability" in sys.argv:
        stability_test()
    else:
        run()
