"""Plantillas comunes a los modos offline y con modelo."""

from revi_demo.models import Hallazgo, Observacion

_REQUISITO = {
    "altura_piso_cielo": "altura de piso a cielo",
    "altura_bajo_viga": "altura libre bajo vigas o instalaciones horizontales",
}


def redactar_observacion(numero: int, hallazgo: Hallazgo) -> Observacion:
    requisito = _REQUISITO[hallazgo.requisito]
    medida = _metros(hallazgo.valor_medido_m)
    minimo = _metros(hallazgo.minimo_exigido_m)
    return Observacion(
        numero=numero,
        recinto=hallazgo.recinto,
        articulo=hallazgo.articulo,
        incumplimiento=(
            f"El recinto {hallazgo.recinto} declara una {requisito} de {medida}, "
            f"inferior al mínimo de {minimo}."
        ),
        fundamento=f"El {hallazgo.articulo} exige para locales habitables una {requisito} mínima de {minimo}.",
        correccion=(
            f"Ajustar el proyecto para que la {requisito} del recinto {hallazgo.recinto} sea igual o "
            f"superior a {minimo}, o justificar su clasificación como local no habitable, "
            "y actualizar planos y EETT."
        ),
    )


def _metros(valor: float) -> str:
    return f"{valor:.2f} m".replace(".", ",")
