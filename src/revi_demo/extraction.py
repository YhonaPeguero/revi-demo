"""Extracción determinista del cuadro de recintos desde una tabla Markdown.

La usa el modo offline. Con un LLM real, la extracción acepta texto libre (ver llm.py).
"""

import math
import re

from revi_demo.models import Recinto, TipoRecinto

_NUMERO = re.compile(r"(\d+(?:[.,]\d+)?)\s*m?", re.IGNORECASE)


class TablaInvalida(ValueError):
    """Una fila incompleta o ambigua impide evaluar el documento."""


def parse_room_table(texto: str) -> list[Recinto]:
    filas = [_celdas(linea) for linea in texto.splitlines() if linea.strip().startswith("|")]
    if len(filas) > 1 and all(re.fullmatch(r":?-+:?", celda) for celda in filas[1]):
        filas.pop(1)
    if len(filas) < 2:
        return []

    columnas = _mapear_columnas(filas[0])
    if not {"nombre", "tipo", "piso_cielo"} <= columnas.keys():
        return []

    recintos = []
    for numero, fila in enumerate(filas[1:], start=1):
        try:
            if len(fila) != len(filas[0]):
                raise ValueError("la cantidad de columnas difiere del encabezado")
            datos = {campo: fila[indice] for campo, indice in columnas.items()}
            recintos.append(_recinto(datos))
        except ValueError as error:
            raise TablaInvalida(f"Cuadro de recintos, fila {numero}: {error}") from error
    return recintos


def _recinto(datos: dict[str, str]) -> Recinto:
    if not datos["nombre"]:
        raise ValueError("falta el nombre del recinto")
    tipo = datos["tipo"].casefold().replace(" ", "_")
    if tipo not in TipoRecinto:
        raise ValueError("el tipo debe ser habitable o no habitable")
    techumbre = datos.get("techumbre", "no").casefold()
    if techumbre not in {"sí", "si", "no"}:
        raise ValueError("indique sí o no para la techumbre inclinada")
    viga = datos.get("viga", "")
    return Recinto(
        nombre=datos["nombre"],
        tipo=TipoRecinto(tipo),
        altura_piso_cielo_m=_metros(datos["piso_cielo"]),
        altura_bajo_viga_m=None if viga in {"", "-", "—"} else _metros(viga),
        bajo_techumbre_inclinada=techumbre != "no",
    )


def _celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().removeprefix("|").removesuffix("|").split("|")]


def _mapear_columnas(encabezado: list[str]) -> dict[str, int]:
    claves = {
        "nombre": ("recinto",),
        "tipo": ("tipo", "uso"),
        "piso_cielo": ("piso a cielo", "piso-cielo"),
        "viga": ("viga",),
        "techumbre": ("techumbre",),
    }
    columnas: dict[str, int] = {}
    for i, titulo in enumerate(encabezado):
        t = titulo.lower()
        for clave, patrones in claves.items():
            if clave not in columnas and any(p in t for p in patrones):
                if clave in {"piso_cielo", "viga"} and re.search(r"\b(?:cm|mm)\b", t):
                    raise TablaInvalida(
                        "El cuadro de recintos debe expresar las alturas en metros."
                    )
                columnas[clave] = i
    return columnas


def _metros(celda: str) -> float:
    coincidencia = _NUMERO.fullmatch(celda)
    if not coincidencia:
        raise ValueError("se esperaba una altura en metros")
    valor = float(coincidencia.group(1).replace(",", "."))
    if not math.isfinite(valor) or valor <= 0:
        raise ValueError("la altura debe ser finita y positiva")
    return valor
