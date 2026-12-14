"""Puerto hacia el LLM y sus dos adaptadores: uno offline y uno con LangChain.

Regla de diseño: el LLM extrae y redacta, pero no decide. Los números, el recinto y el
artículo de cada observación vienen siempre del hallazgo determinista.
"""

from typing import Protocol

from pydantic import BaseModel, Field

from revi_demo.extraction import parse_room_table
from revi_demo.models import Hallazgo, Recinto

_REQUISITO = {
    "altura_piso_cielo": "altura de piso a cielo",
    "altura_bajo_viga": "altura libre bajo vigas o instalaciones horizontales",
}


class Redaccion(BaseModel):
    """Texto que el LLM escribe para un hallazgo."""

    incumplimiento: str
    fundamento: str
    correccion: str


class LLMBackend(Protocol):
    name: str

    def extract_rooms(self, texto: str) -> list[Recinto]: ...

    def draft(self, hallazgo: Hallazgo) -> Redaccion: ...


class MockLLM:
    """Sin API key: extrae con un parser y redacta con plantillas."""

    name = "mock"

    def extract_rooms(self, texto: str) -> list[Recinto]:
        return parse_room_table(texto)

    def draft(self, h: Hallazgo) -> Redaccion:
        requisito = _REQUISITO[h.requisito]
        return Redaccion(
            incumplimiento=(
                f"El recinto {h.recinto} declara una {requisito} de {_m(h.valor_medido_m)}, "
                f"inferior al mínimo de {_m(h.minimo_exigido_m)}."
            ),
            fundamento=f"El {h.articulo} exige para locales habitables una {requisito} mínima de {_m(h.minimo_exigido_m)}.",
            correccion=(
                f"Ajustar el proyecto para que la {requisito} del recinto {h.recinto} sea igual o "
                f"superior a {_m(h.minimo_exigido_m)}, o justificar su clasificación como local no habitable, "
                "y actualizar planos y EETT."
            ),
        )


class _CuadroRecintos(BaseModel):
    recintos: list[Recinto] = Field(description="Recintos del cuadro de superficies o EETT")


class LangChainLLM:
    """Cualquier modelo soportado por init_chat_model, con salida estructurada."""

    def __init__(self, model: str) -> None:
        from langchain.chat_models import init_chat_model  # dependencia opcional [llm]

        self.name = model
        chat = init_chat_model(model, temperature=0)
        self._extractor = chat.with_structured_output(_CuadroRecintos)
        self._writer = chat.with_structured_output(Redaccion)

    def extract_rooms(self, texto: str) -> list[Recinto]:
        prompt = (
            "Eres revisor de la Dirección de Obras Municipales. Extrae los recintos del documento con "
            "su tipo (habitable si es para permanencia de personas: dormitorios, estar, comedor, oficinas; "
            "no_habitable en otro caso), altura de piso a cielo, altura bajo viga si se indica y si está "
            "bajo techumbre inclinada. No inventes valores que no estén en el texto.\n\n" + texto
        )
        return self._extractor.invoke(prompt).recintos

    def draft(self, h: Hallazgo) -> Redaccion:
        prompt = (
            "Redacta una observación de acta de la DOM, en español formal de Chile y en tono neutro, "
            "para este incumplimiento. Usa solo estos datos:\n" + h.model_dump_json()
        )
        return self._writer.invoke(prompt)


def build_llm(model: str) -> LLMBackend:
    return MockLLM() if model == "mock" else LangChainLLM(model)


def _m(valor: float) -> str:
    return f"{valor:.2f} m".replace(".", ",")
