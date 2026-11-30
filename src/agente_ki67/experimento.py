"""Protocolo experimental: selección de pacientes, ajuste de kappa, evaluación y pruebas"""

from __future__ import annotations
import numpy as np

from .ihc4bc import listar_pacientes, cargar_episodio
from .politica import AgenteVoI
from .lineas_base import baseline_grilla, baseline_greedy, baseline_aleatorio
from .metricas import metricas_episodio, prueba_agencia

MIN_CAMPOS = 150             # el presupuesto sí restringe la observación
MIN_HOTSPOT = 0.10           # hay un hotspot que buscar
PRESUPUESTOS = (20, 40, 60)
N_SEMILLAS = 5
SEMILLA_DESARROLLO = 10000
SEMILLA_EVALUACION = 20000
KAPPAS = (0.5, 1.0, 2.0, 3.0)
RIVALES = {"grilla": baseline_grilla, "greedy": baseline_greedy, "aleatorio": baseline_aleatorio}


def seleccionar_pacientes(origen) -> list[str]:
    """Nombres de los pacientes con >= MIN_CAMPOS campos y hotspot >= MIN_HOTSPOT."""
    sel = []
    for nombre in listar_pacientes(origen):
        epi = cargar_episodio(origen, nombre)
        if epi.n_campos >= MIN_CAMPOS and epi.hotspot()[2] >= MIN_HOTSPOT:
            sel.append(nombre)
    return sel


def cargar(origen, nombres) -> list:
    """Carga solo los pacientes pedidos, ordenados por nombre: [(nombre, Episodio), ...]."""
    return [(n, cargar_episodio(origen, n)) for n in sorted(nombres)]


def semilla(base: int, i: int, s: int) -> int:
    """Semilla del episodio: paciente en la posición i, repetición s."""
    return base + 100 * i + s


def correr_agente(epi, presupuesto: int, kappa: float, sem: int):
    """Corre el agente a presupuesto fijo (sin detención). Devuelve (reporte, traza)."""
    traza: list = []
    agente = AgenteVoI(presupuesto=presupuesto, kappa=kappa, umbral_detencion=0.0)
    return agente.ejecutar(epi, np.random.default_rng(sem), traza=traza), traza


# --- ajuste de kappa (solo con desarrollo) ---
def elegir_kappa(errores: dict) -> float:
    """El kappa con menor error medio; si hay empate (6 decimales), el menor."""
    return min(errores, key=lambda k: (round(errores[k], 6), k))


def ajustar_kappa(episodios, kappas=KAPPAS, presupuestos=PRESUPUESTOS, n_semillas: int = N_SEMILLAS):
    """Error medio del agente con cada kappa. Devuelve (kappa elegido, filas por episodio)."""
    filas = []
    for kappa in kappas:
        for i, (nombre, epi) in enumerate(episodios):
            for B in presupuestos:
                for s in range(n_semillas):
                    sem = semilla(SEMILLA_DESARROLLO, i, s)
                    rep, _ = correr_agente(epi, B, kappa, sem)
                    filas.append({"kappa": kappa, "paciente": nombre, "presupuesto": B, "semilla": sem,
                                  "err_hotspot_idx": metricas_episodio(rep, epi)["err_hotspot_idx"]})
    errores = {k: float(np.mean([f["err_hotspot_idx"] for f in filas if f["kappa"] == k])) for k in kappas}
    return elegir_kappa(errores), filas


# --- evaluación (solo con reservados) ---
def evaluar(episodios, kappa: float, presupuestos=PRESUPUESTOS, n_semillas: int = N_SEMILLAS,
            base: int = SEMILLA_EVALUACION):
    """Corre el agente y las líneas base en cada episodio. Devuelve (filas, trazas del agente)."""
    filas, trazas = [], []
    for B in presupuestos:
        for i, (nombre, epi) in enumerate(episodios):
            for s in range(n_semillas):
                sem = semilla(base, i, s)
                rep, traza = correr_agente(epi, B, kappa, sem)
                reportes = {"agente": rep}
                for metodo, fn in RIVALES.items():
                    reportes[metodo] = fn(epi, np.random.default_rng(sem), B)
                for metodo, r in reportes.items():
                    filas.append({"presupuesto": B, "paciente": nombre, "semilla": sem, "metodo": metodo,
                                  "indice_estimado": r["indice_hotspot_estimado"],
                                  **metricas_episodio(r, epi)})
                trazas.append({"presupuesto": B, "paciente": nombre, "s": s, "semilla": sem,
                               "reporte": rep, "pasos": traza})
    return filas, trazas


def errores(filas, metodo: str, presupuestos, por_paciente: bool) -> list[float]:
    """Errores del hotspot de un método, por episodio o promediados por paciente, siempre en el
    mismo orden, para poder parear los métodos."""
    sub = [f for f in filas if f["metodo"] == metodo and f["presupuesto"] in presupuestos]
    sub.sort(key=lambda f: (f["paciente"], f["presupuesto"], f["semilla"]))
    if not por_paciente:
        return [f["err_hotspot_idx"] for f in sub]
    pacientes = sorted({f["paciente"] for f in sub})
    return [float(np.mean([f["err_hotspot_idx"] for f in sub if f["paciente"] == p])) for p in pacientes]


def contrastar(filas, rival: str, presupuestos, por_paciente: bool) -> dict:
    """Wilcoxon pareado unilateral: ¿el error del agente es menor que el del rival?"""
    a = errores(filas, "agente", presupuestos, por_paciente)
    r = errores(filas, rival, presupuestos, por_paciente)
    prueba = prueba_agencia(a, r)
    return {"rival": rival, "unidad": "paciente" if por_paciente else "episodio", "n_pares": len(a),
            "err_agente": float(np.mean(a)), "err_rival": float(np.mean(r)),
            "gana_agente": int(sum(x < y for x, y in zip(a, r))), "p_value": prueba["p_value"]}
