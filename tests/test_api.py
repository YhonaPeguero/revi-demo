import pytest
from fastapi.testclient import TestClient

from revi_demo.api import create_app
from revi_demo.llm import MockLLM


@pytest.fixture
def client():
    with TestClient(create_app(MockLLM())) as c:
        yield c


def test_salud(client):
    assert client.get("/salud").json() == {"estado": "ok", "modo_llm": "mock"}


def test_revision_con_observaciones(client, eett_no_cumple):
    resp = client.post("/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": eett_no_cumple})
    assert resp.status_code == 200
    body = resp.json()
    assert body["acta"]["resultado"] == "con_observaciones"
    assert len(body["hallazgos"]) == 2


def test_documento_vacio_es_rechazado(client):
    resp = client.post("/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": ""})
    assert resp.status_code == 422
