"""Acceso a Gemini, en un solo lugar.

El cliente se crea la primera vez que se usa, no al importar: así el
paquete se puede importar (tests, scripts, la API) sin API key, y la key
se lee después de que quien arranca el proceso haya llamado a load_dotenv().
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import TypeVar

from pydantic import BaseModel, ValidationError

log = logging.getLogger(__name__)

MODEL = "gemini-3.6-flash"


def _config(max_tokens: int, **extra):
    """Configuración común de todas las llamadas.

    Razonamiento mínimo: es un modelo que "piensa" antes de responder y esos
    tokens se descuentan de max_output_tokens. Medido con el modelo real: con
    un tope de 400, el razonamiento usaba 383 y la respuesta salía cortada.
    Ninguna de las tareas de este sistema lo necesita: clasificar, extraer
    filtros y redactar con números que ya vienen calculados.
    """
    from google.genai import types

    return types.GenerateContentConfig(
        max_output_tokens=max_tokens,
        thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
        **extra,
    )


def _check_complete(resp) -> str:
    """Una respuesta cortada por el tope de tokens es un error, no una
    respuesta: mostrarla como si estuviera completa es peor que fallar."""
    cands = getattr(resp, "candidates", None) or []
    reason = getattr(getattr(cands[0], "finish_reason", None), "name", "") if cands else ""
    if reason == "MAX_TOKENS":
        raise LLMError("respuesta cortada por el tope de tokens")
    return (resp.text or "").strip()


T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """El modelo no respondió o respondió algo que no se puede usar."""


@lru_cache(maxsize=1)
def get_client():
    # Import diferido: google-genai solo se carga si de verdad se llama al modelo.
    from google import genai

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise LLMError("falta GEMINI_API_KEY (ver .env.example)")
    return genai.Client(api_key=key)


def call_text(prompt: str, max_tokens: int = 1500) -> str:
    """Texto libre: para redactar (explain, report, followup)."""
    try:
        resp = get_client().models.generate_content(
            model=MODEL, contents=prompt, config=_config(max_tokens),
        )
    except Exception as e:  # el SDK tira varios tipos; para el grafo son lo mismo
        raise LLMError(f"Gemini falló: {e}") from e
    return _check_complete(resp)


def call_structured(prompt: str, schema: type[T], max_tokens: int = 1000) -> T:
    """Salida estructurada: Gemini recibe el schema y la respuesta se valida
    igual con pydantic. Las dos capas son a propósito: el schema reduce la
    probabilidad de basura, la validación garantiza que nunca entre al grafo.
    """
    try:
        resp = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=_config(max_tokens, response_mime_type="application/json",
                           response_schema=schema),
        )
    except Exception as e:
        raise LLMError(f"Gemini falló: {e}") from e

    text = _check_complete(resp)
    try:
        return schema.model_validate_json(text)
    except ValidationError as e:
        log.warning("respuesta estructurada inválida: %s", text[:200])
        raise LLMError("respuesta estructurada inválida") from e
