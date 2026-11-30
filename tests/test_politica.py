"""Pruebas unitarias de la política por valor de la información.

Usan un episodio sintético con gradiente (peak gaussiano) donde "trepar" al hotspot es posible,
para comprobar que el agente localiza el peak y no es peor que la grilla fija (prueba de agencia
en pequeño).
"""

import numpy as np

from agente_ki67.entorno import Isla, Episodio, observar_campo
from agente_ki67.creencia import Creencia
from agente_ki67.politica import AgenteVoI


def _episodio_bump() -> Episodio:
    H = W = 12
    rr, cc = np.mgrid[0:H, 0:W]
    p = 0.05 + 0.6 * np.exp(-(((rr - 9) ** 2 + (cc - 9) ** 2) / 8.0))   # pico en (9, 9)
    cel = np.full((H, W), 1000.0)
    return Episodio("bump", [Isla(0, p, cel)])


def _err(epi, est):
    return abs(est - epi.hotspot()[2])


def _grilla(epi, rng, B):
    cre = Creencia(epi)
    campos = epi.campos()
    for j in np.unique(np.linspace(0, len(campos) - 1, B).round().astype(int)):
        cre.actualizar(campos[int(j)], *observar_campo(epi, campos[int(j)], rng))
    return cre.hotspot_estimado()[2]


def test_agente_no_es_peor_que_la_grilla():
    epi = _episodio_bump()
    ea, eg = [], []
    for s in range(8):
        r = AgenteVoI(presupuesto=25, umbral_detencion=0.0).ejecutar(epi, np.random.default_rng(s))
        ea.append(_err(epi, r["indice_hotspot_estimado"]))
        eg.append(_err(epi, _grilla(epi, np.random.default_rng(100 + s), 25)))
    assert np.mean(ea) <= np.mean(eg)


def test_agente_localiza_cerca_del_pico():
    epi = _episodio_bump()
    r = AgenteVoI(presupuesto=30, umbral_detencion=0.0).ejecutar(epi, np.random.default_rng(0))
    _, (rr, cc) = r["hotspot_estimado"]
    assert abs(rr - 9) <= 3 and abs(cc - 9) <= 3      # cerca del pico verdadero (9, 9)


def test_respeta_presupuesto():
    epi = _episodio_bump()
    r = AgenteVoI(presupuesto=15, umbral_detencion=0.0).ejecutar(epi, np.random.default_rng(0))
    assert r["observaciones"] <= 15


def test_detencion_puede_parar_antes():
    epi = _episodio_bump()
    r = AgenteVoI(presupuesto=60, umbral_detencion=0.03).ejecutar(epi, np.random.default_rng(0))
    assert r["observaciones"] <= 60
