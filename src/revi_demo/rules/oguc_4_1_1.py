"""OGUC art. 4.1.1: altura mínima de los locales habitables.

Texto vigente (DS 47/1992, cifra fijada por DS 217/2002):
"Los locales habitables tendrán una altura mínima de piso a cielo, medida en obra
terminada, de 2,30 m, salvo bajo pasadas de vigas, instalaciones horizontales, y áreas
menores de recintos ubicados directamente bajo techumbres inclinadas."
Bajo vigas o instalaciones horizontales la altura mínima es 2,00 m (cartilla MINVU de
Informe Favorable, sección 4.1 "Condiciones de habitabilidad").

La verificación es determinista: comparar números no necesita un LLM.
"""

from dataclasses import dataclass, field

from revi_demo.models import Hallazgo, Recinto, TipoRecinto

ARTICULO = "Art. 4.1.1 OGUC"
ALTURA_MIN_PISO_CIELO_M = 2.30
ALTURA_MIN_BAJO_VIGA_M = 2.00


@dataclass
class ResultadoRegla:
    recintos_evaluados: int = 0
    hallazgos: list[Hallazgo] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)


def evaluar(recintos: list[Recinto]) -> ResultadoRegla:
    resultado = ResultadoRegla()
    for r in recintos:
        if r.tipo is not TipoRecinto.HABITABLE:
            continue
        if r.bajo_techumbre_inclinada:
            resultado.advertencias.append(
                f"{r.nombre}: se declara bajo techumbre inclinada (excepción del {ARTICULO}). "
                "Verificar en planos que se trate de un área menor del recinto."
            )
            continue
        resultado.recintos_evaluados += 1
        if _menor(r.altura_piso_cielo_m, ALTURA_MIN_PISO_CIELO_M):
            resultado.hallazgos.append(
                Hallazgo(
                    recinto=r.nombre,
                    requisito="altura_piso_cielo",
                    valor_medido_m=r.altura_piso_cielo_m,
                    minimo_exigido_m=ALTURA_MIN_PISO_CIELO_M,
                    articulo=ARTICULO,
                )
            )
        if r.altura_bajo_viga_m is not None and _menor(
            r.altura_bajo_viga_m, ALTURA_MIN_BAJO_VIGA_M
        ):
            resultado.hallazgos.append(
                Hallazgo(
                    recinto=r.nombre,
                    requisito="altura_bajo_viga",
                    valor_medido_m=r.altura_bajo_viga_m,
                    minimo_exigido_m=ALTURA_MIN_BAJO_VIGA_M,
                    articulo=ARTICULO,
                )
            )
    return resultado


def _menor(valor: float, minimo: float) -> bool:
    # Se compara en centímetros para evitar errores de punto flotante (2.3 vs 2.29999).
    return round(valor * 100) < round(minimo * 100)
