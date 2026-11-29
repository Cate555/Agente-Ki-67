"""Diagnóstico de fallas del agente"""

from __future__ import annotations
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))

from agente_ki67 import experimento
from agente_ki67.politica import AgenteVoI
from agente_ki67.lineas_base import baseline_grilla


def _isla_de_accion(accion: str) -> int:
    """'observar_campo(isla=3, fila=1, col=0)' -> 3"""
    return int(accion.split("isla=")[1].split(",")[0])


def diagnosticar(eps_res, presupuesto: int, n_semillas: int = 5,
                 semilla_base: int = experimento.SEMILLA_BASE) -> dict:
    sesgo_a, sesgo_g, isla_ok, cobertura, sesgo_glob = [], [], [], [], []
    for ep_idx, (_, epi) in enumerate(eps_res):
        _, _, idx_true = epi.hotspot()
        isla_true = epi.hotspot()[0]
        for s in range(n_semillas):
            semilla = semilla_base + ep_idx * 100 + s      # mismas semillas que el protocolo
            tr: list = []
            rep = AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(
                epi, np.random.default_rng(semilla), traza=tr)
            sesgo_a.append(rep["indice_hotspot_estimado"] - idx_true)
            sesgo_glob.append(rep["indice_global_estimado"] - epi.indice_global)
            isla_ok.append(rep["hotspot_estimado"][0] == isla_true)
            vistas, nuevas = set(), 0
            for paso in tr:
                i = _isla_de_accion(paso["accion"])
                if i not in vistas:
                    vistas.add(i)
                    nuevas += 1
            cobertura.append(nuevas / len(tr))
            rg = baseline_grilla(epi, np.random.default_rng(semilla), presupuesto)
            sesgo_g.append(rg["indice_hotspot_estimado"] - idx_true)
    sa, sg = np.array(sesgo_a), np.array(sesgo_g)
    return {
        "presupuesto": presupuesto,
        "sesgo_hotspot_agente": round(float(sa.mean()), 4),
        "frac_subestima_agente": round(float((sa < 0).mean()), 3),
        "sesgo_hotspot_grilla": round(float(sg.mean()), 4),
        "frac_subestima_grilla": round(float((sg < 0).mean()), 3),
        "acierto_isla_agente": round(float(np.mean(isla_ok)), 3),
        "frac_pasos_isla_nueva": round(float(np.mean(cobertura)), 3),
        "sesgo_global_agente": round(float(np.mean(sesgo_glob)), 4),
        "n": len(sa),
    }


def agencia_por_paciente(eps_res, presupuesto: int, n_semillas: int = 5,
                         semilla_base: int = experimento.SEMILLA_BASE) -> dict:
    """Prueba de agencia con el PACIENTE como unidad: promedia el error de las semillas de cada
    paciente y aplica Wilcoxon pareado unilateral sobre los promedios (evita tratar como
    independientes las semillas de un mismo paciente)."""
    from agente_ki67.metricas import metricas_episodio, prueba_agencia
    err_a, err_g, gana = [], [], 0
    for ep_idx, (_, epi) in enumerate(eps_res):
        ea, eg = [], []
        for s in range(n_semillas):
            semilla = semilla_base + ep_idx * 100 + s
            ra = AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(
                epi, np.random.default_rng(semilla))
            rg = baseline_grilla(epi, np.random.default_rng(semilla), presupuesto)
            ea.append(metricas_episodio(ra, epi)["err_hotspot_idx"])
            eg.append(metricas_episodio(rg, epi)["err_hotspot_idx"])
        err_a.append(float(np.mean(ea)))
        err_g.append(float(np.mean(eg)))
        gana += int(err_a[-1] < err_g[-1])
    r = prueba_agencia(err_a, err_g)
    return {"presupuesto": presupuesto, "n_pacientes": len(err_a),
            "pacientes_agente_mejor": gana, "p_value_por_paciente": round(r["p_value"], 4)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Diagnóstico de fallas del agente Ki-67.")
    ap.add_argument("--data", required=True)
    ap.add_argument("--presupuestos", type=int, nargs="+", default=[20, 40, 60])
    args = ap.parse_args()

    eps = experimento.seleccionar_episodios(args.data)
    _, res = experimento.particion_reservada([n for n, _ in eps])
    eps_res = [(n, e) for (n, e) in eps if n in set(res)]

    filas = [diagnosticar(eps_res, B) for B in args.presupuestos]
    ruta = BASE / "results" / "diagnostico_fallas.csv"
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    print("Episodios reservados:")
    for n, e in eps_res:
        print(f"  {n:<24} campos={e.n_campos:<4} islas={len(e.islas):<3} "
              f"hotspot={e.hotspot()[2]:.3f} global={e.indice_global:.3f}")
    for f in filas:
        print(f)
    print(f"Escrito {ruta}")

    pp = [agencia_por_paciente(eps_res, B) for B in args.presupuestos]
    ruta2 = BASE / "results" / "agencia_por_paciente.csv"
    with open(ruta2, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pp[0].keys()))
        w.writeheader()
        w.writerows(pp)
    for f in pp:
        print(f)
    print(f"Escrito {ruta2}")


if __name__ == "__main__":
    main()
