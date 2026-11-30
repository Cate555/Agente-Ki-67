"""Métricas y prueba estadística"""

from __future__ import annotations
import numpy as np
from scipy.stats import wilcoxon

from .entorno import Episodio

CLAVES = ["err_hotspot_idx", "acierto_isla", "err_loc_celdas",
          "acierto_grado", "err_indice_global", "observaciones"]


def grado_clinico(indice: float) -> int:
    """Categoría de grado por el índice Ki-67: 0 (<10%), 1 (10–30%), 2 (>30%)."""
    return 0 if indice < 0.10 else (1 if indice < 0.30 else 2)


def metricas_episodio(reporte: dict, episodio: Episodio) -> dict:
    """Métricas de un episodio comparando el reporte contra la verdad de referencia."""
    i_est, rc_est = reporte["hotspot_estimado"]
    i_true, rc_true, idx_true = episodio.hotspot()
    acierto_isla = int(i_est == i_true)
    if acierto_isla and rc_est is not None:
        err_loc = float(np.hypot(rc_est[0] - rc_true[0], rc_est[1] - rc_true[1]))
    else:
        err_loc = float("nan")                     # isla distinta: no hay distancia comparable
    return {
        "err_hotspot_idx": abs(reporte["indice_hotspot_estimado"] - idx_true),
        "acierto_isla": acierto_isla,
        "err_loc_celdas": err_loc,
        "acierto_grado": int(grado_clinico(reporte["indice_hotspot_estimado"])
                             == grado_clinico(idx_true)),
        "err_indice_global": abs(reporte["indice_global_estimado"] - episodio.indice_global),
        "observaciones": float(reporte["observaciones"]),
    }


def resumir(filas_por_metodo: dict) -> dict:
    """Agrega por método: (media, desviación) de cada métrica sobre todos los episodios×semillas."""
    out = {}
    for metodo, filas in filas_por_metodo.items():
        agg = {}
        for k in CLAVES:
            vals = np.array([f[k] for f in filas], dtype=float)
            vals = vals[~np.isnan(vals)]
            agg[k] = (float(vals.mean()), float(vals.std())) if len(vals) else (float("nan"),) * 2
        out[metodo] = agg
    return out


def prueba_agencia(err_agente, err_grilla) -> dict:
    """Wilcoxon pareado unilateral: ¿el error del hotspot del agente es MENOR que el de la grilla
    fija? Devuelve estadístico, p-valor y las medias."""
    a = np.asarray(err_agente, dtype=float)
    g = np.asarray(err_grilla, dtype=float)
    try:
        stat, p = wilcoxon(a, g, alternative="less")
    except ValueError:                             # p. ej. todas las diferencias son cero
        stat, p = float("nan"), float("nan")
    return {"estadistico": float(stat), "p_value": float(p),
            "media_err_agente": float(a.mean()), "media_err_grilla": float(g.mean()),
            "n_pares": int(len(a))}
