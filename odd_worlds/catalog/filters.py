"""Filtros sobre el catálogo: qué puede pedir el LLM y cómo se aplica.

Un filtro es una lista de condiciones. Cada condición numérica es un
intervalo [low, high] (uno de los dos puede faltar) y cada condición
categórica es una igualdad. Antes había seis operadores (gt, gte, lt, lte,
between, eq) que el LLM podía combinar de formas inconsistentes y que
relax tenía que tratar uno por uno; con intervalos, aflojar un filtro es
siempre lo mismo: mover low hacia abajo o high hacia arriba.

La diferencia entre "mayor" y "mayor o igual" se descarta a propósito:
en variables continuas medidas con error no cambia nada.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, model_validator

# Columnas numéricas que el usuario puede filtrar, con la descripción que
# ve el LLM. Incluye st_teff aunque no esté en el modelo: filtrar por tipo
# de estrella es una pregunta natural ("alrededor de enanas rojas").
NUMERIC = {
    "pl_orbper": "período orbital en días",
    "pl_rade": "radio en radios terrestres",
    "pl_bmasse": "masa en masas terrestres",
    "pl_dens": "densidad en g/cm³",
    "pl_eqt": "temperatura de equilibrio en kelvin",
    "pl_orbeccen": "excentricidad orbital (0 = circular)",
    "st_teff": "temperatura de la estrella en kelvin",
    # Para explorar y priorizar observaciones: con qué se elige un objetivo.
    "pl_tsm": "TSM, métrica de espectroscopía de transmisión (Kempton+2018); más alto = mejor objetivo",
    "pl_esm": "ESM, métrica de espectroscopía de emisión (Kempton+2018); más alto = mejor objetivo",
    "sy_kmag": "brillo de la estrella en banda K (magnitud: más bajo = más brillante)",
    "disc_year": "año de descubrimiento",
}

# Valores tal como aparecen en PSCompPars.
DISCOVERY_METHODS = (
    "Transit", "Radial Velocity", "Microlensing", "Imaging",
    "Transit Timing Variations", "Eclipse Timing Variations",
    "Orbital Brightness Modulation", "Pulsar Timing", "Astrometry",
    "Pulsation Timing Variations", "Disk Kinematics",
)

Column = Literal["pl_orbper", "pl_rade", "pl_bmasse", "pl_dens", "pl_eqt",
                 "pl_orbeccen", "st_teff", "pl_tsm", "pl_esm", "sy_kmag", "disc_year",
                 "discoverymethod"]


class Condition(BaseModel):
    column: Column
    low: float | None = Field(None, description="límite inferior, si lo hay")
    high: float | None = Field(None, description="límite superior, si lo hay")
    equals: str | None = Field(None, description="solo para discoverymethod")

    @model_validator(mode="after")
    def _coherente(self):
        if self.column == "discoverymethod":
            if self.low is not None or self.high is not None:
                raise ValueError("discoverymethod no admite rangos")
            if self.equals not in DISCOVERY_METHODS:
                raise ValueError(f"método desconocido: {self.equals!r}")
        else:
            if self.equals is not None:
                raise ValueError(f"{self.column} es numérica: usar low/high")
            if self.low is None and self.high is None:
                raise ValueError(f"{self.column}: falta low o high")
            if self.low is not None and self.high is not None and self.low > self.high:
                raise ValueError(f"{self.column}: intervalo vacío")
        return self


class FilterSpec(BaseModel):
    """Lo que devuelve el LLM. Lista vacía = sin filtros (todo el catálogo)."""
    conditions: list[Condition] = Field(default_factory=list)


def apply_filters(df: pd.DataFrame, conditions: list[dict]) -> pd.DataFrame:
    """Aplica las condiciones (como dicts, que es como viven en el estado)."""
    mask = pd.Series(True, index=df.index)
    for c in conditions:
        col = df[c["column"]]
        if c.get("equals") is not None:
            mask &= col == c["equals"]
        if c.get("low") is not None:
            mask &= col >= c["low"]
        if c.get("high") is not None:
            mask &= col <= c["high"]
    return df[mask]


def describe(conditions: list[dict]) -> str:
    """Texto legible para el informe y la traza: 'pl_rade ≤ 1.6; ...'."""
    if not conditions:
        return "ninguno (catálogo completo)"
    parts = []
    for c in conditions:
        col = c["column"]
        if c.get("equals") is not None:
            parts.append(f"{col} = {c['equals']}")
        elif c.get("low") is not None and c.get("high") is not None:
            parts.append(f"{c['low']:g} ≤ {col} ≤ {c['high']:g}")
        elif c.get("low") is not None:
            parts.append(f"{col} ≥ {c['low']:g}")
        else:
            parts.append(f"{col} ≤ {c['high']:g}")
    return "; ".join(parts)


# ── relajación ───────────────────────────────────────────────────────
# Un escalón = 10 percentiles del catálogo por cada límite. Se mide en
# percentiles y no en unidades porque las columnas tienen escalas muy
# distintas (días, kelvin, excentricidad, variables que abarcan órdenes de
# magnitud): "30% más" significa cosas muy distintas en cada una, en cambio
# "10% más del catálogo" significa lo mismo en todas. Con 3 intentos, un
# límite se mueve a lo sumo 30 percentiles de lo que se pidió.
RELAX_STEP = 0.10


def relaxable(conditions: list[dict]) -> bool:
    """Las igualdades (método de descubrimiento) no se aflojan: no hay un
    "método parecido". Solo los límites numéricos."""
    return any(c.get("equals") is None for c in conditions)


def relax_step(df: pd.DataFrame, conditions: list[dict]) -> tuple[list[dict], str | None]:
    """Afloja un escalón la condición que hoy es el cuello de botella.

    Cuello de botella = la condición que, si se sacara, más planetas
    agregaría dado el resto de las condiciones. Mirar cada filtro solo
    (lo que se hacía antes) ignora que interactúan: un filtro que solo
    descarta mucho puede no ser el que limita en combinación con los demás.

    Devuelve las condiciones nuevas y una nota "antes → después".
    """
    candidates = [i for i, c in enumerate(conditions) if c.get("equals") is None]
    if not candidates:
        return conditions, None

    def without(i):
        return len(apply_filters(df, [c for j, c in enumerate(conditions) if j != i]))

    i = max(candidates, key=without)  # max devuelve el primero ante empates
    old = conditions[i]
    new = dict(old)
    values = df[old["column"]].dropna().to_numpy()

    if old.get("low") is not None:
        q = round(float((values < old["low"]).mean()) - RELAX_STEP, 6)
        new["low"] = float(np.quantile(values, q)) if q > 0 else None
    if old.get("high") is not None:
        q = round(float((values <= old["high"]).mean()) + RELAX_STEP, 6)
        new["high"] = float(np.quantile(values, q)) if q < 1 else None

    out = list(conditions)
    if new["low"] is None and new["high"] is None:
        del out[i]
        after = "sin límite"
    else:
        out[i] = new
        after = describe([new])
    return out, f"{describe([old])} → {after}"
