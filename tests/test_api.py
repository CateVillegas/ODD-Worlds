"""API: la expuesta al frontend. Se testea con un grafo falso."""

from fastapi.testclient import TestClient


class _Graph:
    def __init__(self, exc=None):
        self.exc = exc

    def invoke(self, state, config):
        if self.exc:
            raise self.exc
        return {"answer": "hola", "trace": ["route → greeting (conf=0.90)"]}


def _client(graph):
    from api import create_app
    return TestClient(create_app(graph=graph))


def test_chat_ok_y_crea_thread():
    r = _client(_Graph()).post("/chat", json={"message": "hola"})
    assert r.status_code == 200 and r.json()["answer"] == "hola" and r.json()["thread_id"]


def test_error_interno_no_se_filtra_al_cliente():
    r = _client(_Graph(RuntimeError("clave=SECRETA en /ruta/interna"))).post("/chat", json={"message": "x"})
    assert r.status_code == 500
    assert "SECRETA" not in r.text and "ruta" not in r.text


def test_mensaje_vacio_o_enorme_se_rechaza():
    c = _client(_Graph())
    assert c.post("/chat", json={"message": "  "}).status_code == 422
    assert c.post("/chat", json={"message": "x" * 5000}).status_code == 422


def test_dataset_ya_no_existe():
    assert _client(_Graph()).get("/dataset").status_code == 404


# ── datos estructurados para la interfaz ─────────────────────────────
# Un análisis son 20 planetas con score, atribución, calidad, TSM y JWST:
# en prosa no se pueden ordenar, comparar ni exportar. La API devuelve los
# datos además del texto, y solo en el turno que los produjo.

_RESULT = {"pl_name": "X b", "anomaly_score": 1.0, "anomaly_type": "pl_dens",
           "quality_status": "ok", "quality_flag": "", "z_pl_dens": -4.2}


class _StateGraph:
    def __init__(self, state):
        self.state = state

    def invoke(self, state, config):
        return self.state


def test_analisis_devuelve_datos_estructurados():
    state = {"answer": "informe", "intent": "analysis",
             "trace": ["route → analysis (conf=0.90)", "query → 120 planetas", "score → 120 puntuados",
                       "observability → 1 recomendados"],
             "filters": [{"column": "pl_rade", "low": None, "high": 1.6, "equals": None}],
             "subset_size": 120, "relaxed": ["pl_rade: 1.6 → 1.9"],
             "results": [_RESULT],
             "suspects": [{**_RESULT, "pl_name": "Roto b", "quality_status": "sospechoso",
                           "quality_flag": "densidad físicamente imposible"}],
             "recommendations": [{"pl_name": "X b", "pl_tsm": 50.0, "tsm_percentile": 90.0,
                                  "quality_status": "ok"}]}
    body = _client(_StateGraph(state)).post("/chat", json={"message": "rocosos raros"}).json()
    a = body["analysis"]
    assert body["intent"] == "analysis"
    assert a["status"] == "scored" and a["subset_size"] == 120
    assert a["filters"][0]["column"] == "pl_rade" and a["relaxed"] == ["pl_rade: 1.6 → 1.9"]
    assert a["results"][0]["z_pl_dens"] == -4.2
    assert a["recommendations"][0]["pl_name"] == "X b"
    assert a["suspects"][0]["quality_flag"] == "densidad físicamente imposible"


def test_datos_insuficientes_tambien_se_informan():
    state = {"answer": "no alcanza", "intent": "analysis",
             "trace": ["query → 30 planetas", "insufficient → 30 < 100, no se puntúa"],
             "filters": [], "subset_size": 30, "relaxed": [], "results": [], "recommendations": []}
    a = _client(_StateGraph(state)).post("/chat", json={"message": "x"}).json()["analysis"]
    assert a["status"] == "insufficient" and a["subset_size"] == 30 and a["results"] == []


def test_seguimiento_no_repite_el_analisis_anterior():
    # El checkpointer conserva results del turno anterior; este turno no analizó.
    state = {"answer": "el primero es…", "intent": "followup",
             "trace": ["route → followup (conf=0.90)", "followup → respondido"],
             "results": [_RESULT], "subset_size": 120}
    body = _client(_StateGraph(state)).post("/chat", json={"message": "y el primero?"}).json()
    assert body["analysis"] is None and body["intent"] == "followup"


def test_poblacion_para_el_grafico(catalog):
    from odd_worlds.catalog.anomaly import FEATURES
    from odd_worlds.catalog.fetch import complete_catalog

    r = _client(_Graph()).get("/population")
    assert r.status_code == 200
    body = r.json()
    assert set(FEATURES) <= set(body["columns"])
    n = len(complete_catalog())
    assert all(len(body["columns"][c]) == n for c in FEATURES)
    assert len(body["pl_name"]) == n
    # Las columnas filtrables, para marcar en el gráfico qué planetas entran
    # en la pregunta. Con vacíos (excentricidad): null, no NaN, que no es JSON.
    from odd_worlds.catalog.filters import NUMERIC
    assert set(NUMERIC) <= set(body["columns"]) and len(body["discoverymethod"]) == n


def test_poblacion_sin_nan(catalog):
    import json

    catalog.loc[catalog.index[:5], "pl_orbeccen"] = float("nan")
    r = _client(_Graph()).get("/population")
    assert r.status_code == 200
    json.loads(r.text)  # JSON estricto: falla con NaN
    assert r.json()["columns"]["pl_orbeccen"][:5] == [None] * 5
