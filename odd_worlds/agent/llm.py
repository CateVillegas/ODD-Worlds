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


def call_text(prompt: str, max_tokens: int = 800) -> str:
    """Texto libre: para redactar (explain, report, followup)."""
    from google.genai import types

    try:
        resp = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(max_output_tokens=max_tokens),
        )
    except Exception as e:  # el SDK tira varios tipos; para el grafo son lo mismo
        raise LLMError(f"Gemini falló: {e}") from e
    return (resp.text or "").strip()


def call_structured(prompt: str, schema: type[T], max_tokens: int = 400) -> T:
    """Salida estructurada: Gemini recibe el schema y la respuesta se valida
    igual con pydantic. Las dos capas son a propósito: el schema reduce la
    probabilidad de basura, la validación garantiza que nunca entre al grafo.
    """
    from google.genai import types

    try:
        resp = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=max_tokens,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
    except Exception as e:
        raise LLMError(f"Gemini falló: {e}") from e

    try:
        return schema.model_validate_json(resp.text or "")
    except ValidationError as e:
        log.warning("respuesta estructurada inválida: %s", (resp.text or "")[:200])
        raise LLMError("respuesta estructurada inválida") from e
