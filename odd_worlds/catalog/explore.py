"""Explorar el catálogo: filtrar, ordenar, listar y contar.

Es el otro uso de la herramienta, además de la rareza: quien arma una
propuesta de observación necesita preguntas como "los más fríos", "cuántos
hay alrededor de enanas rojas" o "los de mayor TSM entre los rocosos". Sin
esto tendría que bajar el CSV y abrir un notebook, que es justo lo que el
proyecto quiere ahorrarle.

Todo es pandas y determinista: el modelo traduce la pregunta a un
ExploreSpec y redacta con lo que devuelve esta función, nunca al revés.
"""

from __future__ import annotations

from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field

from odd_worlds.catalog.filters import NUMERIC, Condition, apply_filters

# Lo que se puede ordenar: las mismas columnas numéricas que se pueden filtrar.
SortColumn = Literal[tuple(NUMERIC)]  # type: ignore[valid-type]

# Una lista es para leerla en pantalla; más de 50 filas ya es un CSV.
MAX_LIMIT = 50


class ExploreSpec(BaseModel):
    """Lo que devuelve el modelo al traducir una pregunta de exploración."""
    conditions: list[Condition] = Field(default_factory=list)
    sort_by: SortColumn | None = Field(None, description="columna para ordenar; null para solo contar o listar")
    descending: bool = Field(True, description="true = de mayor a menor ('los más ...')")
    limit: int = Field(10, ge=1, le=MAX_LIMIT)


def explore(df: pd.DataFrame, conditions: list[dict], sort_by: str | None,
            descending: bool, limit: int) -> tuple[pd.DataFrame, int]:
    """Devuelve las primeras `limit` filas y cuántas cumplen en total.

    Si se ordena por una columna, los planetas sin ese dato quedan afuera:
    un planeta sin temperatura medida no puede estar entre "los más fríos",
    y ponerlo al final de la lista sería mostrar un vacío como si fuera un
    valor. El orden es estable (mergesort) para que dos corridas iguales
    devuelvan la misma lista ante empates.
    """
    sub = apply_filters(df, conditions)
    if sort_by:
        sub = sub[sub[sort_by].notna()].sort_values(sort_by, ascending=not descending, kind="mergesort")
    return sub.head(limit), len(sub)
