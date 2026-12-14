"""Modelos de dominio. Los nombres siguen el lenguaje de la DOM (recinto, hallazgo, acta)."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class TipoRecinto(StrEnum):
    HABITABLE = "habitable"
    NO_HABITABLE = "no_habitable"


class DocumentoExpediente(BaseModel):
    """Un documento del expediente, por ejemplo las especificaciones técnicas (EETT)."""

    expediente: str = Field(description="Identificador o nombre del expediente")
    titulo: str
    contenido: str = Field(min_length=1, description="Texto del documento")


class Recinto(BaseModel):
    nombre: str
    tipo: TipoRecinto
    altura_piso_cielo_m: float = Field(gt=0, description="Altura de piso a cielo en obra terminada")
    altura_bajo_viga_m: float | None = Field(
        default=None, gt=0, description="Altura libre bajo vigas o instalaciones horizontales"
    )
    bajo_techumbre_inclinada: bool = False


class Hallazgo(BaseModel):
    """Incumplimiento detectado de forma determinista. El LLM nunca lo crea ni lo modifica."""

    recinto: str
    requisito: Literal["altura_piso_cielo", "altura_bajo_viga"]
    valor_medido_m: float
    minimo_exigido_m: float
    articulo: str


class Observacion(BaseModel):
    numero: int
    recinto: str
    articulo: str
    incumplimiento: str
    fundamento: str
    correccion: str


class Acta(BaseModel):
    expediente: str
    resultado: Literal["sin_observaciones", "con_observaciones", "no_evaluable"]
    observaciones: list[Observacion]
    advertencias: list[str]
    texto: str


class RevisionResponse(BaseModel):
    modo_llm: str
    recintos: list[Recinto]
    hallazgos: list[Hallazgo]
    acta: Acta
