"""Protocolo experimental y prueba de agencia"""

from __future__ import annotations
import numpy as np

from .ihc4bc import listar_pacientes, cargar_episodio
from .politica import AgenteVoI
from .lineas_base import baseline_grilla, baseline_greedy, baseline_aleatorio
from .metricas import metricas_episodio, resumir, prueba_agencia

SEMILLA_BASE = 100
FRAC_RESERVADA = 0.30
PRESUPUESTOS = (20, 40, 60)
MIN_CAMPOS = 150         # episodios con grilla grande (el presupuesto sí restringe)
MIN_HOTSPOT = 0.10       # episodios con un hotspot clínicamente marcado (≥10%)


def seleccionar_episodios(origen, min_campos: int = MIN_CAMPOS, min_hotspot: float = MIN_HOTSPOT):
    """Carga los pacientes y conserva los que tienen ≥ min_campos y hotspot ≥ min_hotspot.
    Devuelve [(nombre_csv, Episodio), ...]."""
    sel = []
    for nombre in listar_pacientes(origen):
        epi = cargar_episodio(origen, nombre)
        if epi.n_campos >= min_campos and epi.hotspot()[2] >= min_hotspot:
            sel.append((nombre, epi))
    return sel


def particion_reservada(nombres, frac: float = FRAC_RESERVADA, semilla: int = SEMILLA_BASE):
    """Separa (desarrollo, reservados) de forma reproducible. Reservados = frac del total."""
    rng = np.random.default_rng(semilla)
    idx = rng.permutation(len(nombres))
    n_res = max(1, int(round(len(nombres) * frac)))
    reservados = {nombres[i] for i in idx[:n_res]}
    desarrollo = [n for n in nombres if n not in reservados]
    return desarrollo, sorted(reservados)


def _metodos(presupuesto: int):
    return {
        "agente":    lambda epi, rng: AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(epi, rng),
        "grilla":    lambda epi, rng: baseline_grilla(epi, rng, presupuesto),
        "greedy":    lambda epi, rng: baseline_greedy(epi, rng, presupuesto),
        "aleatorio": lambda epi, rng: baseline_aleatorio(epi, rng, presupuesto),
    }


def correr_metodos(episodios, presupuesto: int, n_semillas: int = 5,
                   semilla_base: int = SEMILLA_BASE):
    """Corre agente + líneas base sobre los episodios × semillas a un presupuesto dado."""
    metodos = _metodos(presupuesto)
    filas = {m: [] for m in metodos}
    err_pareado = {"agente": [], "grilla": []}
    for ep_idx, (_, epi) in enumerate(episodios):
        for s in range(n_semillas):
            semilla = semilla_base + ep_idx * 100 + s
            for m, fn in metodos.items():
                met = metricas_episodio(fn(epi, np.random.default_rng(semilla)), epi)
                filas[m].append(met)
                if m in err_pareado:
                    err_pareado[m].append(met["err_hotspot_idx"])
    return filas, err_pareado


def barrido_presupuesto(episodios, presupuestos=PRESUPUESTOS, n_semillas: int = 5,
                        semilla_base: int = SEMILLA_BASE):
    """Corre el experimento para cada presupuesto. Devuelve {B: {"resumen":..., "agencia":...}}."""
    resultados = {}
    for B in presupuestos:
        filas, err = correr_metodos(episodios, B, n_semillas, semilla_base)
        resultados[B] = {
            "resumen": resumir(filas),
            "agencia": prueba_agencia(err["agente"], err["grilla"]),
        }
    return resultados
