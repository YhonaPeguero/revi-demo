from revi_demo.extraction import parse_room_table
from revi_demo.models import TipoRecinto


def test_parsea_cuadro_con_decimales_con_coma(eett_no_cumple):
    recintos = {r.nombre: r for r in parse_room_table(eett_no_cumple)}
    assert recintos["Dormitorio 2"].altura_piso_cielo_m == 2.25
    assert recintos["Estar-comedor"].altura_bajo_viga_m == 1.95
    assert recintos["Dormitorio 1"].altura_bajo_viga_m is None
    assert recintos["Bodega"].tipo is TipoRecinto.NO_HABITABLE
    assert recintos["Estudio altillo"].bajo_techumbre_inclinada


def test_texto_sin_tabla_no_devuelve_recintos():
    assert parse_room_table("Memoria explicativa sin cuadro de recintos.") == []


def test_acepta_unidad_en_metros_y_viga_vacia():
    tabla = "| Recinto | Tipo | Piso a cielo | Viga |\n| Sala | Habitable | 2.40 m | |"
    [sala] = parse_room_table(tabla)
    assert sala.altura_piso_cielo_m == 2.4
    assert sala.altura_bajo_viga_m is None
