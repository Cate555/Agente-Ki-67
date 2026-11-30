"""Pruebas unitarias de las líneas base"""

import numpy as np

from agente_ki67.entorno import Isla, Episodio
from agente_ki67.lineas_base import (baseline_grilla, baseline_greedy,
                                      baseline_aleatorio, baseline_exhaustivo)

CLAVES = {"indice_hotspot_estimado", "hotspot_estimado", "indice_global_estimado",
          "observaciones", "desviacion_final"}


def _epi() -> Episodio:
    H = W = 10
    rr, cc = np.mgrid[0:H, 0:W]
    p = 0.05 + 0.6 * np.exp(-(((rr - 7) ** 2 + (cc - 7) ** 2) / 6.0))
    return Episodio("b", [Isla(0, p, np.full((H, W), 1000.0))])


def test_bases_devuelven_reporte():
    epi = _epi()
    rng = np.random.default_rng(0)
    for rep in (baseline_grilla(epi, rng, 15),
                baseline_greedy(epi, rng, 15),
                baseline_aleatorio(epi, rng, 15)):
        assert CLAVES <= set(rep)
        assert 0.0 <= rep["indice_hotspot_estimado"] <= 1.0


def test_grilla_respeta_presupuesto():
    rep = baseline_grilla(_epi(), np.random.default_rng(0), 15)
    assert rep["observaciones"] <= 15


def test_exhaustivo_acierta_el_hotspot():
    epi = _epi()
    rep = baseline_exhaustivo(epi, np.random.default_rng(0))
    assert abs(rep["indice_hotspot_estimado"] - epi.hotspot()[2]) < 0.12
