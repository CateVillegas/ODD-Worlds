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
