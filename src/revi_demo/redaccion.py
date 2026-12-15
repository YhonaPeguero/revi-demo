"""Plantillas comunes a los modos offline y con modelo."""

from revi_demo.models import Hallazgo, Observacion

_REQUISITO = {
    "altura_piso_cielo": "altura de piso a cielo",
    "altura_bajo_viga": "altura libre bajo vigas o instalaciones horizontales",
}


def redactar_observacion(numero: int, h: Hallazgo) -> Observacion:
  requisito = _REQUISITO[h.requisito]
  return Observacion(
    numero=numero,
    recinto=h.recinto,
    articulo=h.articulo,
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


def _m(valor: float) -> str:
  return f"{valor:.2f} m".replace(".", ",")
