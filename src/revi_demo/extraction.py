"""Extracción determinista del cuadro de recintos desde una tabla Markdown.

La usa el modo offline. Con un LLM real, la extracción acepta texto libre (ver llm.py).
"""

import re

from revi_demo.models import Recinto, TipoRecinto

_NUMERO = re.compile(r"(\d+(?:[.,]\d+)?)")


def parse_room_table(texto: str) -> list[Recinto]:
    filas = [_celdas(linea) for linea in texto.splitlines() if linea.strip().startswith("|")]
    filas = [f for f in filas if f and not all(set(c) <= set("-: ") for c in f)]
    if len(filas) < 2:
        return []

    columnas = _mapear_columnas(filas[0])
    if not {"nombre", "tipo", "piso_cielo"} <= columnas.keys():
        return []

    recintos = []
    for fila in filas[1:]:
        piso_cielo = _numero(fila[columnas["piso_cielo"]])
        if piso_cielo is None:
            continue
        viga = _numero(fila[columnas["viga"]]) if "viga" in columnas else None
        techumbre = "techumbre" in columnas and fila[columnas["techumbre"]].lower().startswith("s")
        recintos.append(
            Recinto(
                nombre=fila[columnas["nombre"]],
                tipo=_tipo(fila[columnas["tipo"]]),
                altura_piso_cielo_m=piso_cielo,
                altura_bajo_viga_m=viga,
                bajo_techumbre_inclinada=techumbre,
            )
        )
    return recintos


def _celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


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
                columnas[clave] = i
    return columnas


def _numero(celda: str) -> float | None:
    m = _NUMERO.search(celda)
    return float(m.group(1).replace(",", ".")) if m else None


def _tipo(celda: str) -> TipoRecinto:
    return TipoRecinto.NO_HABITABLE if "no" in celda.lower() else TipoRecinto.HABITABLE
