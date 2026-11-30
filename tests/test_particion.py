"""Pruebas de la partición con pacientes inventados. No usan la semilla real del sorteo."""

import json

import pytest

from agente_ki67 import particion as pt

OTROS = [f"Patient_{i}_{900000 + i}.csv" for i in range(16)]
NOMBRES = [*pt.PROBADOS, *OTROS]
SEMILLAS = range(50)


def _csv(imagen: str, inicio: int) -> str:
    return "imagen,flag,n,dab\n" + f"{imagen},a,30," + ",".join(str(inicio + k) for k in range(25))


def test_16_y_8_y_ningun_probado_queda_reservado():
    assert pt.SEMILLA_PARTICION not in SEMILLAS
    for s in SEMILLAS:
        dev, res = pt.sortear(NOMBRES, s)
        assert len(dev) == 16 and len(res) == 8
        assert set(dev) | set(res) == set(NOMBRES) and not set(dev) & set(res)
        assert set(pt.PROBADOS) <= set(dev)


def test_sorteo_reproducible_y_cambia_con_la_semilla():
    assert pt.sortear(NOMBRES, 3) == pt.sortear(NOMBRES[::-1], 3)
    assert len({tuple(pt.sortear(NOMBRES, s)[1]) for s in SEMILLAS}) > 1


def test_rechaza_si_falta_un_probado_o_se_repite_un_caseid():
    with pytest.raises(ValueError):
        pt.sortear(NOMBRES[1:], 1)
    with pytest.raises(ValueError):
        pt.sortear([*NOMBRES, "Patient_99_900000.csv"], 1)


@pytest.mark.parametrize("dev, res", [
    ({"Patient_1_10.csv": _csv("a", 0)}, {"Patient_1_10.csv": _csv("b", 100)}),     # archivo
    ({"Patient_1_10.csv": _csv("a", 0)}, {"Patient_2_10.csv": _csv("b", 100)}),     # caseid
    ({"Patient_1_10.csv": _csv("a", 0)}, {"Patient_2_20.csv": _csv("a", 100)}),     # imagen
    ({"Patient_1_10.csv": _csv("a", 0)}, {"Patient_2_20.csv": _csv("b", 0)}),       # lista DAB
])
def test_detecta_muestras_repetidas(dev, res):
    with pytest.raises(ValueError):
        pt.verificar_sin_repetidos(dev, res)


def test_mismo_indice_con_distinto_caseid_es_valido():
    pt.verificar_sin_repetidos({"Patient_1_10.csv": _csv("a", 0)}, {"Patient_1_20.csv": _csv("b", 100)})


def test_cargar_rechaza_una_particion_con_un_probado_reservado(tmp_path):
    ruta = tmp_path / "particion.json"
    ruta.write_text(json.dumps({"desarrollo": OTROS, "reservados": [pt.PROBADOS[0]]}), encoding="utf-8")
    with pytest.raises(ValueError):
        pt.cargar_particion(ruta)
