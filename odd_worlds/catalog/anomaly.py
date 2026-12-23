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
   del modelo mirando las 5 variables juntas (puede detectar rarezas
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

# Las variables del modelo. La excentricidad NO está, aunque rareza.md la
# nombra: en el catálogo el 59% vale exactamente 0 y casi ninguno de esos
# ceros trae error (se ajustó la órbita asumiéndola circular). Con ella
# adentro el modelo aprendía esa convención. Ver experiments/eccentricity.py
# y reports/eccentricity.md. Se sigue mostrando como contexto y se puede
# usar como filtro.
FEATURES = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt"]

# Variables a las que se les aplica log: las que tienen distribución
# muy sesgada (rango de varios órdenes de magnitud).
LOG_COLS = ["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens"]

# Umbral de z-score para considerar una variable "extrema".
Z_THRESHOLD = 3.0

# Factor de consistencia de la MAD con el desvío estándar de una normal
# (1 / Φ⁻¹(3/4)).
MAD_TO_SIGMA = 1.4826

# Elegido con experiments/stability.py (10 semillas independientes; ver
# reports/stability.md). Criterio: la menor cantidad de árboles cuyo PEOR
# caso entre las 10 semillas comparte al menos 18 del top 20 con una
# referencia de 5.000 árboles.
N_ESTIMATORS = 500


def load_and_clean() -> pd.DataFrame:
    """Carga el catálogo y descarta planetas sin las variables del modelo."""
    df = pd.read_csv(CATALOG)
    before = len(df)
    df = df.dropna(subset=FEATURES).copy()
    print(f"catálogo: {before} planetas, {len(df)} con las variables del modelo completas")
    return df


def prepare_features(df: pd.DataFrame, features: list[str] | None = None) -> pd.DataFrame:
    """Aplica log donde la distribución lo necesita.

    No se usa StandardScaler: Isolation Forest corta al azar dentro
    del rango de cada variable, así que una transformación lineal
    no cambia el ranking. Lo que importa es la forma.
    """
    X = df[features or FEATURES].copy()
    for col in [c for c in LOG_COLS if c in X.columns]:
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
    for col in X.columns:
        mad = MAD_TO_SIGMA * (X[col] - X[col].median()).abs().median()
        out[col] = mad if mad > 0 else X[col].std()
    return pd.Series(out)


def attribute(X: pd.DataFrame) -> pd.DataFrame:
    """Z-score robusto por variable: cuántas dispersiones se aleja de la mediana.

    Recibe la matriz ya transformada (prepare_features), la misma del modelo.

    Usa mediana y MAD (median absolute deviation) en vez de media y desvío
    porque son robustos a outliers — justamente lo que estamos buscando.

    Con signo: positivo es por encima de la mediana. "Densidad rara" no
    explica nada si no dice si es por alta o por baja.
    """
    sigma = robust_sigma(X)
    zscores = pd.DataFrame(index=X.index)
    for col in X.columns:
        zscores[f"z_{col}"] = (X[col] - X[col].median()) / sigma[col]

    return zscores


# Cada planeta se compara solo en las variables que se midieron. A la mitad
# del catálogo el archivo le completó la masa o el radio con una relación
# masa-radio; con esos valores adentro, el modelo aprendía "lo normal" de
# una fórmula y cambiaba qué planetas medidos parecían raros
# (reports/measured_only.md). En orden de preferencia: cada planeta usa la
# primera comparación para la que tiene todo medido y que reúne suficientes
# planetas comparables.
LENSES = {
    "completo": FEATURES,
    # masa calculada: la densidad también, porque sale de la masa
    "sin_masa": ["pl_orbper", "pl_rade", "pl_eqt"],
    # radio calculado (velocidad radial, imagen directa): ídem densidad
    "sin_radio": ["pl_orbper", "pl_bmasse", "pl_eqt"],
}

# Mismo piso que el grafo (reports/min_subset.md): por debajo de 100
# planetas el tope del ranking depende demasiado de cuáles tocaron.
MIN_COMPARABLES = 100


def eligibility(df: pd.DataFrame) -> pd.DataFrame:
    """Qué planetas tienen medidas las variables de cada comparación."""
    prov = provenance(df)
    radius = ~prov["radius_calculated"]
    return pd.DataFrame({
        "completo": (prov["mass_source"] == "medida") & radius,
        "sin_masa": radius,
        # msini es una masa mínima, pero es una medición, no una fórmula
        "sin_radio": prov["mass_source"].isin(["medida", "msini"]),
    }, index=df.index)


def _percentile(raw: np.ndarray) -> np.ndarray:
    """Fracción de los comparables que son menos raros. Los scores de dos
    modelos distintos no se pueden comparar entre sí; los percentiles sí
    dicen lo mismo en los dos: "más raro que el 99% de sus comparables"."""
    order = raw.argsort().argsort()
    return (order + 1) / len(raw)


def analyze(df: pd.DataFrame, n_estimators: int = N_ESTIMATORS,
            random_state: int = 42, features: list[str] | None = None,
            reference: pd.DataFrame | None = None,
            min_comparables: int = MIN_COMPARABLES) -> pd.DataFrame:
    """El pipeline completo sobre un subconjunto, en un solo lugar.

    Lo usan el grafo, el CLI y los experimentos. Devuelve una copia ordenada
    de más a menos raro, con:
      anomaly_score  percentil de rareza entre sus comparables (0 a 1);
                     NaN si no hubo suficientes comparables
      compared_on    en qué comparación se puntuó (LENSES)
      z_<variable>   atribución; NaN en las variables que no se midieron

    features: si se pasa, un solo modelo con esas variables y sin mirar
    procedencia (lo usan los experimentos que comparan conjuntos de variables).
    reference: la población contra la que se juzga si un error de medición
    es grande (el catálogo completo, en el grafo). La rareza es relativa a
    la pregunta; la calidad de una medición no. Sin reference se usa df.
    """
    df = df.copy()
    if features is not None:
        lenses = {"completo": features}
        elig = pd.DataFrame({"completo": True}, index=df.index)
    else:
        lenses, elig = LENSES, eligibility(df)

    score = pd.Series(np.nan, index=df.index)
    compared = pd.Series(None, index=df.index, dtype=object)
    z = pd.DataFrame(np.nan, index=df.index, columns=[f"z_{f}" for f in FEATURES])
    for lens, feats in lenses.items():
        pool = elig[lens].to_numpy()
        todo = pool & compared.isna().to_numpy()
        if pool.sum() < min_comparables or not todo.any():
            continue
        # Se entrena con TODOS los que tienen medidas estas variables (también
        # los que ya se puntuaron en una comparación más completa): son
        # comparables legítimos en estas variables.
        X = prepare_features(df[pool], feats)
        pct = pd.Series(_percentile(score_anomalies(X, n_estimators, random_state)), index=X.index)
        zl = attribute(X)
        idx = df.index[todo]
        score[idx] = pct[idx]
        compared[idx] = lens
        z.loc[idx, zl.columns] = zl.loc[idx].to_numpy()

    df["anomaly_score"] = score
    df["compared_on"] = compared
    df = pd.concat([df, z], axis=1)
    z_cols = z.columns.tolist()
    df["anomaly_type"] = df.apply(lambda row: top_two_drivers(row, z_cols), axis=1)
    df["mass_source"] = provenance(df)["mass_source"]
    df["tags"] = context_tags(df)
    X_all = prepare_features(df, features)
    sigma = robust_sigma(prepare_features(reference, features)) if reference is not None else None
    df = pd.concat([df, flag_quality(df, X_all, sigma)], axis=1)
    return df.sort_values("anomaly_score", ascending=False, na_position="last")


def top_two_drivers(row: pd.Series, z_cols: list[str]) -> str:
    """Las dos variables con mayor desvío absoluto, entre las que se usaron.

    Si ninguna supera el umbral, la rareza está en la combinación
    de parámetros — el caso más interesante.
    """
    used = [c for c in z_cols if pd.notna(row[c])]
    if not used:
        return "sin comparables"
    sorted_z = sorted(used, key=lambda c: abs(row[c]), reverse=True)
    if abs(row[sorted_z[0]]) < Z_THRESHOLD:
        return "combinación"
    return ", ".join(c.replace("z_", "") for c in sorted_z[:2])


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


def flag_quality(df: pd.DataFrame, X: pd.DataFrame, sigma: pd.Series | None = None) -> pd.DataFrame:
    """Estado de calidad de cada planeta. Marca, no descarta.

    Cuatro estados, en orden de gravedad (se reporta el más grave):
    - "sospechoso": confirmación cuestionada (pl_controv_flag), densidad
      físicamente imposible, o incertidumbre mayor que media dispersión.
    - "valor calculado": la masa o el radio los completó el archivo con una
      relación masa-radio. El score no los usa (LENSES), pero el planeta se
      comparó en menos variables y, para observarlo, falta medir esa masa.
    - "sin error reportado": alguna variable no trae incertidumbre. Antes
      contaba como limpio porque NaN > umbral da False.
    - "ok": medido, con errores reportados y razonables.

    sigma: dispersión de referencia por variable. Si no se pasa, la de X;
    el grafo pasa la del catálogo completo para que el estado de un planeta
    no cambie según la pregunta.
    """
    if sigma is None:
        sigma = robust_sigma(X)
    suspect = [[] for _ in range(len(df))]
    missing = [[] for _ in range(len(df))]

    def add(lists, mask, text):
        for i in np.flatnonzero(np.asarray(mask)):
            lists[i].append(text)

    # Un valor que puso una fórmula no se juzga como medición: no entra al
    # modelo (LENSES), así que ni su error ni su ausencia de error dicen nada
    # de cuánto confiar en el score. La densidad sale de masa y radio.
    prov = provenance(df)
    mass_calc = (prov["mass_source"] == "calculada").to_numpy()
    rad_calc = prov["radius_calculated"].to_numpy()
    unused = {"pl_bmasse": mass_calc, "pl_rade": rad_calc, "pl_dens": mass_calc | rad_calc}
    calculated = pd.Series(mass_calc | rad_calc, index=df.index)

    if "pl_controv_flag" in df.columns:
        add(suspect, df["pl_controv_flag"] == 1, "confirmación cuestionada")
    lo, hi = DENSITY_RANGE
    bad_dens = ((df["pl_dens"] > hi) | (df["pl_dens"] < lo)).to_numpy() & ~unused["pl_dens"]
    add(suspect, bad_dens, "densidad físicamente imposible")
    for col in X.columns:  # las variables que ve el modelo
        used = ~unused.get(col, np.zeros(len(df), bool))
        if f"{col}err1" not in df.columns:
            add(missing, used, col)
            continue
        e = _model_space_error(df, col)
        add(missing, e.isna().to_numpy() & used, col)
        add(suspect, (e > UNCERTAINTY_FRACTION * sigma[col]).to_numpy() & used,
            f"incertidumbre alta en {col}")

    status, notes = [], []
    for i in range(len(df)):
        if suspect[i]:
            status.append("sospechoso")
            notes.append("; ".join(suspect[i]))
        elif calculated.iloc[i]:
            status.append("valor calculado")
            if mass_calc[i]:
                notes.append("masa calculada por el archivo: se compara sin masa ni densidad")
            else:
                notes.append("radio calculado por el archivo: se compara sin radio ni densidad")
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
    # Sin dato de procedencia se asume medido. fillna(False): con columnas de
    # tipo string, comparar contra un vacío da NA y no False.
    calc = ((mass_ref == CALCULATED) | (prov == "M-R relationship")).fillna(False).astype(bool)
    source = pd.Series("medida", index=df.index)
    source[(prov == "Msini").fillna(False).astype(bool)] = "msini"
    source[calc] = "calculada"
    radius_ref = df.get("pl_rade_ref", pd.Series(index=df.index, dtype="string"))
    return pd.DataFrame({
        "mass_source": source,
        "radius_calculated": (radius_ref == CALCULATED).fillna(False).astype(bool).to_numpy(),
    }, index=df.index)


# ── etiquetas de contexto ────────────────────────────────────
# El score dice "raro"; estas reglas dicen si ese tipo de rareza ya tiene
# nombre en la literatura. Son fijas y con fuente: no las decide el modelo
# ni el LLM. Solo se ponen con valores medidos.

EARTH_PER_JUPITER = 317.83

# Límite de quemado de deuterio, ~13 masas de Júpiter: la línea de trabajo
# del IAU entre planeta y enana marrón (Spiegel, Burrows & Milsom 2011,
# ApJ 727, 57). El archivo de la NASA incluye objetos de hasta 30.
BROWN_DWARF_MASS = 13 * EARTH_PER_JUPITER

# Período ultracorto: menos de un día (Sanchis-Ojeda et al. 2014, ApJ 787, 47).
USP_PERIOD = 1.0

# Super-puff: masa baja con un radio enorme. Los umbrales varían en la
# literatura; se usa la definición de trabajo más común (masa < 30 M⊕ y
# densidad < 0,3 g/cm³), que remite a Lee & Chiang 2016 (ApJ 817, 90).
SUPERPUFF = {"max_mass": 30.0, "max_density": 0.3}


def context_tags(df: pd.DataFrame) -> pd.Series:
    """Lista de etiquetas por planeta."""
    prov = provenance(df)
    mass_any = prov["mass_source"].isin(["medida", "msini"]).to_numpy()
    both = ((prov["mass_source"] == "medida") & ~prov["radius_calculated"]).to_numpy()
    # msini es una masa mínima: si ya supera el límite, la real también.
    bd = mass_any & (df["pl_bmasse"] > BROWN_DWARF_MASS).to_numpy()
    usp = (df["pl_orbper"] < USP_PERIOD).to_numpy()
    puff = both & ((df["pl_bmasse"] < SUPERPUFF["max_mass"])
                   & (df["pl_dens"] < SUPERPUFF["max_density"])).to_numpy()
    out = []
    for i in range(len(df)):
        tags = []
        if bd[i]:
            tags.append("masa de enana marrón (> 13 Júpiter)")
        if usp[i]:
            tags.append("período ultracorto (< 1 día)")
        if puff[i]:
            tags.append("super-puff (densidad < 0,3 g/cm³)")
        out.append(tags)
    return pd.Series(out, index=df.index, dtype=object)


def _fmt_ecc(e) -> str:
    """La excentricidad es contexto y puede faltar."""
    return "s/d" if e is None or pd.isna(e) else f"{e:.2f}"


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
              f"Teq={row['pl_eqt']:.0f}K  e={_fmt_ecc(row['pl_orbeccen'])}")
        print()
    return ranked


if __name__ == "__main__":
    run()
