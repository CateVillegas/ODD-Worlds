"""Rutas del proyecto, calculadas desde la ubicación del paquete.

Con rutas relativas ("data/...") todo dependía de arrancar el proceso
desde la raíz del repo: un test, un notebook o uvicorn lanzado desde otra
carpeta no encontraban los datos.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
