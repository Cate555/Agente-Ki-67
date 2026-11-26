"""Pruebas unitarias de los límites de seguridad. Autora: Vinka Azócar Drápela."""

import numpy as np

from agente_ki67.entorno import Isla, Episodio
from agente_ki67.seguridad import verificar_limites


def _epi() -> Episodio:
    p = np.array([[0.05, 0.50], [0.05, 0.05]])
    return Episodio("x", [Isla(0, p, np.full((2, 2), 1000.0))])


def _reporte(obs=4, idx=0.5):
    return {"indice_hotspot_estimado": idx, "hotspot_estimado": (0, (0, 1)),
            "indice_global_estimado": 0.16, "observaciones": obs, "desviacion_final": 0.0}


def test_sin_violaciones_cuando_todo_bien():
    tr = [{"percepcion": {"positivos": 100, "nucleos": 200}}]
    assert verificar_limites(tr, _reporte(), _epi(), 4) == []


def test_detecta_exceso_de_presupuesto():
    v = verificar_limites([], _reporte(obs=9), _epi(), 4)
    assert any(x["limite"] == "presupuesto_respetado" for x in v)


def test_detecta_indice_fuera_de_rango():
    v = verificar_limites([], _reporte(idx=1.5), _epi(), 4)
    assert any(x["limite"] == "indice_en_rango" for x in v)
