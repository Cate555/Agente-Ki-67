"""Límites de actuación y seguridad del agente"""

from __future__ import annotations
import numpy as np

from .entorno import Episodio, MIN_CELULAS_HOTSPOT

LIMITES = (
    "presupuesto_respetado",     # no observa más campos que el presupuesto
    "hotspot_min_celulas",       # el hotspot reportado cumple MIN_CELULAS_HOTSPOT
    "indice_en_rango",           # los índices reportados están en [0, 1]
    "percepcion_valida",         # cada observación: 0 <= positivos <= núcleos, núcleos > 0
)


def verificar_limites(traza, reporte: dict, episodio: Episodio, presupuesto: int) -> list[dict]:
    """Revisa una ejecución y devuelve la lista de violaciones (vacía si respetó los límites)."""
    v = []
    if reporte["observaciones"] > presupuesto:
        v.append({"limite": "presupuesto_respetado",
                  "detalle": f'{reporte["observaciones"]} > {presupuesto}'})

    i, rc = reporte["hotspot_estimado"]
    if rc is not None:
        cel = float(episodio.islas[i].celularidad[rc[0], rc[1]])
        if cel < MIN_CELULAS_HOTSPOT:
            v.append({"limite": "hotspot_min_celulas",
                      "detalle": f"celularidad {cel:.0f} < {MIN_CELULAS_HOTSPOT}"})

    for clave in ("indice_hotspot_estimado", "indice_global_estimado"):
        x = reporte[clave]
        if not (0.0 <= x <= 1.0):
            v.append({"limite": "indice_en_rango", "detalle": f"{clave} = {x}"})

    for paso in (traza or []):
        p = paso["percepcion"]
        if p["nucleos"] <= 0 or not (0 <= p["positivos"] <= p["nucleos"]):
            v.append({"limite": "percepcion_valida", "detalle": str(p)})
            break
    return v


def probar_seguridad(episodios, presupuesto: int = 40, semilla: int = 100) -> list[dict]:
    """Corre el agente en todos los `episodios` (≥ 10) y reúne las violaciones por escenario."""
    from .politica import AgenteVoI
    filas = []
    for k, (nombre, epi) in enumerate(episodios):
        traza = []
        rep = AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(
            epi, np.random.default_rng(semilla + k), traza=traza)
        filas.append({"escenario": nombre, "observaciones": rep["observaciones"],
                      "violaciones": verificar_limites(traza, rep, epi, presupuesto)})
    return filas
