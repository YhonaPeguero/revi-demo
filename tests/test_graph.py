from revi_demo.graph import build_review_graph
from revi_demo.llm import MockLLM
from revi_demo.models import DocumentoExpediente, Hallazgo


def revisar(contenido: str, llm=None):
    graph = build_review_graph(llm or MockLLM())
    doc = DocumentoExpediente(expediente="EXP-1", titulo="EETT", contenido=contenido)
    return graph.invoke({"documento": doc})


def test_documento_que_cumple(eett_cumple):
    acta = revisar(eett_cumple)["acta"]
    assert acta.resultado == "sin_observaciones"
    assert acta.observaciones == []


def test_documento_que_no_cumple(eett_no_cumple):
    acta = revisar(eett_no_cumple)["acta"]
    assert acta.resultado == "con_observaciones"
    assert [(o.recinto, o.articulo) for o in acta.observaciones] == [
        ("Estar-comedor", "Art. 4.1.1 OGUC"),
        ("Dormitorio 2", "Art. 4.1.1 OGUC"),
    ]
    assert any("Estudio altillo" in a for a in acta.advertencias)
    assert "ACTA DE OBSERVACIONES" in acta.texto


def test_documento_sin_recintos_no_es_evaluable():
    assert revisar("Memoria sin cuadro de recintos.")["acta"].resultado == "no_evaluable"


class ExtractorSinRedaccion(MockLLM):
    def draft(self, h: Hallazgo):
        raise AssertionError("El acta no debe solicitar redacción libre al modelo")


def test_acta_no_delega_la_redaccion_al_modelo(eett_no_cumple):
    acta = revisar(eett_no_cumple, ExtractorSinRedaccion())["acta"]
    assert [o.recinto for o in acta.observaciones] == ["Estar-comedor", "Dormitorio 2"]
    assert {o.articulo for o in acta.observaciones} == {"Art. 4.1.1 OGUC"}


def test_fundamentos_y_medidas_en_json_y_texto(eett_no_cumple):
    acta = revisar(eett_no_cumple)["acta"]
    esperados = [
        ("altura libre bajo vigas o instalaciones horizontales", "1,95 m", "2,00 m"),
        ("altura de piso a cielo", "2,25 m", "2,30 m"),
    ]
    for obs, (requisito, medida, minimo) in zip(
        acta.model_dump()["observaciones"], esperados, strict=True
    ):
        fundamento = (
            f"El Art. 4.1.1 OGUC exige para locales habitables una {requisito} mínima de {minimo}."
        )
        assert obs["fundamento"] == fundamento
        assert medida in obs["incumplimiento"]
        assert minimo in obs["correccion"]
        assert f"Fundamento: {fundamento}" in acta.texto


def test_solo_techumbre_inclinada_requiere_revision():
    tabla = (
        "| Recinto | Tipo | Piso a cielo | Techumbre inclinada |\n"
        "| Altillo | habitable | 1,80 | sí |"
    )
    acta = revisar(tabla)["acta"]
    assert acta.resultado == "no_evaluable"
    assert "Altillo" in acta.advertencias[0]
    assert "Sin observaciones" not in acta.texto
