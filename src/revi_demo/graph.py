"""Grafo LangGraph: extraer -> verificar -> (redactar) -> acta."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from revi_demo.llm import LLMBackend
from revi_demo.models import Acta, DocumentoExpediente, Hallazgo, Observacion, Recinto, TipoRecinto
from revi_demo.rules import oguc_4_1_1


class ReviewState(TypedDict, total=False):
    documento: DocumentoExpediente
    recintos: list[Recinto]
    hallazgos: list[Hallazgo]
    advertencias: list[str]
    observaciones: list[Observacion]
    acta: Acta


def build_review_graph(llm: LLMBackend):
    def extraer(state: ReviewState) -> ReviewState:
        return {"recintos": llm.extract_rooms(state["documento"].contenido)}

    def verificar(state: ReviewState) -> ReviewState:
        resultado = oguc_4_1_1.evaluar(state["recintos"])
        return {"hallazgos": resultado.hallazgos, "advertencias": resultado.advertencias}

    def redactar(state: ReviewState) -> ReviewState:
        observaciones = []
        for i, h in enumerate(state["hallazgos"], start=1):
            texto = llm.draft(h)
            # Recinto y artículo salen del hallazgo, no del LLM.
            observaciones.append(Observacion(numero=i, recinto=h.recinto, articulo=h.articulo, **texto.model_dump()))
        return {"observaciones": observaciones}

    def armar_acta(state: ReviewState) -> ReviewState:
        return {"acta": _assemble_acta(state)}

    def siguiente(state: ReviewState) -> str:
        return "redactar" if state["hallazgos"] else "acta"

    g = StateGraph(ReviewState)
    g.add_node("extraer", extraer)
    g.add_node("verificar", verificar)
    g.add_node("redactar", redactar)
    g.add_node("acta", armar_acta)
    g.add_edge(START, "extraer")
    g.add_edge("extraer", "verificar")
    g.add_conditional_edges("verificar", siguiente, ["redactar", "acta"])
    g.add_edge("redactar", "acta")
    g.add_edge("acta", END)
    return g.compile()


def _assemble_acta(state: ReviewState) -> Acta:
    doc = state["documento"]
    observaciones = state.get("observaciones", [])
    advertencias = list(state.get("advertencias", []))
    habitables = [r for r in state.get("recintos", []) if r.tipo is TipoRecinto.HABITABLE]

    if not habitables:
        resultado = "no_evaluable"
        advertencias.append("No se encontraron locales habitables con altura declarada en el documento.")
    elif observaciones:
        resultado = "con_observaciones"
    else:
        resultado = "sin_observaciones"

    lineas = [
        "ACTA DE OBSERVACIONES (borrador)",
        f"Expediente: {doc.expediente}",
        f"Documento revisado: {doc.titulo}",
        f"Norma verificada: {oguc_4_1_1.ARTICULO}",
        "",
    ]
    if observaciones:
        for o in observaciones:
            lineas += [
                f"{o.numero}. {o.recinto} ({o.articulo})",
                f"   Incumplimiento: {o.incumplimiento}",
                f"   Fundamento: {o.fundamento}",
                f"   Corrección: {o.correccion}",
            ]
    elif resultado == "sin_observaciones":
        lineas.append("Sin observaciones respecto de la norma verificada.")
    if advertencias:
        lineas += ["", "Puntos a verificar por el revisor:"] + [f"- {a}" for a in advertencias]

    return Acta(
        expediente=doc.expediente,
        resultado=resultado,
        observaciones=observaciones,
        advertencias=advertencias,
        texto="\n".join(lineas),
    )
