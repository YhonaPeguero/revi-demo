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
    resp = client.post(
        "/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": eett_no_cumple}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["acta"]["resultado"] == "con_observaciones"
    assert len(body["hallazgos"]) == 2


def test_documento_vacio_es_rechazado(client):
    resp = client.post(
        "/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": ""}
    )
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "fila",
    [
        "| Sala | habitable |",
        "| Sala | habitable | -2,40 |",
        "| Sala | habitable | 0 |",
        "| Sala | habitable | 230 cm |",
        "| Sala | habitable | sin dato |",
        "| Sala | desconocido | 2,40 |",
    ],
)
def test_tabla_invalida_no_produce_acta_parcial(client, fila):
    tabla = "| Recinto | Tipo | Piso a cielo |\n| Oficina | habitable | 2,50 |\n" + fila
    respuesta = client.post(
        "/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": tabla}
    )
    assert respuesta.status_code == 422
    assert "fila 2" in respuesta.json()["detail"]


def test_rechaza_encabezado_en_centimetros(client):
    tabla = "| Recinto | Tipo | Piso a cielo (cm) |\n| Sala | habitable | 220 |"
    respuesta = client.post(
        "/revisiones", json={"expediente": "EXP-1", "titulo": "EETT", "contenido": tabla}
    )
    assert respuesta.status_code == 422
    assert "metros" in respuesta.json()["detail"]
