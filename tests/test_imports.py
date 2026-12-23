"""Importar el paquete no tiene que tener efectos secundarios.

Si importar el grafo exige la API key o carga el modelo de embeddings,
no se puede testear nada sin Gemini, y cada proceso que lo importa
(tests, scripts, la API) paga ese costo aunque no lo use.
"""

import importlib
import subprocess
import sys


def test_importar_grafo_no_exige_api_key():
    # Proceso aparte: así el entorno y la caché de módulos son limpios.
    code = (
        "import os; os.environ.pop('GEMINI_API_KEY', None);"
        "import odd_worlds.agent.graph"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]


def test_importar_grafo_no_carga_sentence_transformers():
    code = (
        "import os, sys; os.environ['GEMINI_API_KEY']='x';"
        "import odd_worlds.agent.graph;"
        "assert 'sentence_transformers' not in sys.modules"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
