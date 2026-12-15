import pytest

from revi_demo.models import Recinto, TipoRecinto
from revi_demo.rules import oguc_4_1_1


def recinto(altura: float, viga: float | None = None, **kw) -> Recinto:
    return Recinto(
        nombre="R",
        tipo=kw.pop("tipo", TipoRecinto.HABITABLE),
        altura_piso_cielo_m=altura,
        altura_bajo_viga_m=viga,
        **kw,
    )


@pytest.mark.parametrize(
    "altura, incumple", [(2.30, False), (2.3000001, False), (2.29, True), (2.50, False)]
)
def test_altura_piso_cielo_en_el_limite(altura, incumple):
    assert bool(oguc_4_1_1.evaluar([recinto(altura)]).hallazgos) is incumple


def test_altura_bajo_viga():
    hallazgos = oguc_4_1_1.evaluar([recinto(2.40, viga=1.99)]).hallazgos
    assert [h.requisito for h in hallazgos] == ["altura_bajo_viga"]
    assert oguc_4_1_1.evaluar([recinto(2.40, viga=2.00)]).hallazgos == []


def test_recintos_no_habitables_no_se_evaluan():
    assert oguc_4_1_1.evaluar([recinto(2.00, tipo=TipoRecinto.NO_HABITABLE)]).hallazgos == []


def test_techumbre_inclinada_queda_como_advertencia():
    resultado = oguc_4_1_1.evaluar([recinto(1.80, bajo_techumbre_inclinada=True)])
    assert resultado.hallazgos == []
    assert len(resultado.advertencias) == 1
