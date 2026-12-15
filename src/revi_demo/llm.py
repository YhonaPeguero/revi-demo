"""Extracción de recintos con un parser local o un modelo de LangChain."""

from typing import Protocol

from pydantic import BaseModel, Field

from revi_demo.extraction import parse_room_table
from revi_demo.models import Recinto


class LLMBackend(Protocol):
    name: str

    def extract_rooms(self, texto: str) -> list[Recinto]: ...


class MockLLM:
    """Sin API key: extrae con un parser."""

    name = "mock"

    def extract_rooms(self, texto: str) -> list[Recinto]:
        return parse_room_table(texto)


class _CuadroRecintos(BaseModel):
    recintos: list[Recinto] = Field(description="Recintos del cuadro de superficies o EETT")


class LangChainLLM:
    """Cualquier modelo soportado por init_chat_model, con salida estructurada."""

    def __init__(self, model: str) -> None:
        from langchain.chat_models import init_chat_model  # dependencia opcional [llm]

        self.name = model
        chat = init_chat_model(model, temperature=0)
        self._extractor = chat.with_structured_output(_CuadroRecintos)

    def extract_rooms(self, texto: str) -> list[Recinto]:
        prompt = (
            "Eres revisor de la Dirección de Obras Municipales. Extrae los recintos del documento con "
            "su tipo (habitable si es para permanencia de personas: dormitorios, estar, comedor, oficinas; "
            "no_habitable en otro caso), altura de piso a cielo, altura bajo viga si se indica y si está "
            "bajo techumbre inclinada. No inventes valores que no estén en el texto.\n\n" + texto
        )
        return self._extractor.invoke(prompt).recintos


def build_llm(model: str) -> LLMBackend:
    return MockLLM() if model == "mock" else LangChainLLM(model)
