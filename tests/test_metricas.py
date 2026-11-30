"""Pruebas unitarias de métricas y prueba de agencia"""

import numpy as np

from agente_ki67.entorno import Isla, Episodio
from agente_ki67.metricas import grado_clinico, metricas_episodio, prueba_agencia


def _epi() -> Episodio:
    p = np.array([[0.05, 0.50], [0.05, 0.05]])
    return Episodio("x", [Isla(0, p, np.full((2, 2), 1000.0))])


def test_grado_clinico():
    assert grado_clinico(0.05) == 0 and grado_clinico(0.20) == 1 and grado_clinico(0.50) == 2


def test_metricas_con_hotspot_perfecto():
    epi = _epi()
    rep = {"indice_hotspot_estimado": 0.50, "hotspot_estimado": (0, (0, 1)),
           "indice_global_estimado": epi.indice_global, "observaciones": 4, "desviacion_final": 0.0}
    m = metricas_episodio(rep, epi)
    assert m["err_hotspot_idx"] < 1e-9
    assert m["acierto_isla"] == 1 and m["err_loc_celdas"] == 0.0


def test_prueba_agencia_detecta_mejora():
    r = prueba_agencia([0.01] * 10, [0.05] * 10)
    assert r["p_value"] < 0.05 and r["media_err_agente"] < r["media_err_grilla"]
