from revi_demo.graph import build_review_graph
from revi_demo.llm import MockLLM, Redaccion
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


class LLMQueInventa(MockLLM):
    """Simula un LLM que alucina datos en su redacción."""

    def draft(self, h: Hallazgo) -> Redaccion:
        return Redaccion(incumplimiento="x", fundamento="Art. 9.9.9", correccion="y")


def test_recinto_y_articulo_no_dependen_del_llm(eett_no_cumple):
    obs = revisar(eett_no_cumple, LLMQueInventa())["acta"].observaciones
    assert {o.articulo for o in obs} == {"Art. 4.1.1 OGUC"}
    assert [o.recinto for o in obs] == ["Estar-comedor", "Dormitorio 2"]
