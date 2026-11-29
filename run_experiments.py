"""Comando único: reproduce la tabla principal, guarda las trazas y chequea los límites.

Uso:
    python scripts/run_experiments.py --data <RUTA_SSD>/IHC4BC_Ki67/labels

Genera:
    results/tabla_principal.csv   (métricas por presupuesto y método, en el 30% reservado)
    results/agencia.csv           (prueba de agencia: Wilcoxon agente vs grilla fija)
    results/seguridad.csv         (violaciones de límites en >=10 escenarios)
    traces/traza_exito.json, traza_falla.json, traza_seguridad.json  (las tres comentadas en el informe)
    traces/episodios/B<presupuesto>/<paciente>_s<semilla>.json      (traza de TODOS los episodios
        reservados del agente, con la misma semilla que produjo la tabla principal)
    traces/episodios/indice.csv                                     (índice de esas trazas)

"""
from __future__ import annotations
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))

from agente_ki67 import experimento, seguridad          # noqa: E402
from agente_ki67.metricas import metricas_episodio       # noqa: E402
from agente_ki67.politica import AgenteVoI               # noqa: E402
from agente_ki67.lineas_base import baseline_grilla      # noqa: E402

METODOS = ["agente", "grilla", "greedy", "aleatorio"]


def escribir_tabla(resultados, ruta: Path) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["presupuesto", "metodo", "err_hotspot_idx_media", "err_hotspot_idx_std",
                    "acierto_isla", "acierto_grado", "err_indice_global", "observaciones"])
        for B, r in resultados.items():
            s = r["resumen"]
            for m in METODOS:
                mm = s[m]
                w.writerow([B, m, round(mm["err_hotspot_idx"][0], 4), round(mm["err_hotspot_idx"][1], 4),
                            round(mm["acierto_isla"][0], 3), round(mm["acierto_grado"][0], 3),
                            round(mm["err_indice_global"][0], 4), round(mm["observaciones"][0], 1)])


def escribir_agencia(resultados, ruta: Path) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["presupuesto", "media_err_agente", "media_err_grilla", "p_value", "n_pares"])
        for B, r in resultados.items():
            a = r["agencia"]
            w.writerow([B, round(a["media_err_agente"], 4), round(a["media_err_grilla"], 4),
                        round(a["p_value"], 6), a["n_pares"]])


def guardar_trazas(episodios, presupuesto: int, destino: Path) -> None:
    """Corre el agente en los episodios reservados y guarda las trazas de un éxito, una falla y
    un escenario de seguridad (el episodio más pequeño)."""
    corridas = []
    for k, (nombre, epi) in enumerate(episodios):
        tr = []
        rep = AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(
            epi, np.random.default_rng(100 + k), traza=tr)
        err = metricas_episodio(rep, epi)["err_hotspot_idx"]
        corridas.append((err, nombre, epi, rep, tr))

    def volcar(tipo, err, nombre, epi, rep, tr, extra=None):
        doc = {"tipo": tipo, "episodio": nombre, "err_hotspot_idx": round(err, 4),
               "hotspot_verdadero": round(epi.hotspot()[2], 4),
               "reporte": _serializable(rep), "pasos": tr}
        if extra:
            doc.update(extra)
        (destino / f"traza_{tipo}.json").write_text(
            json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")

    exito = min(corridas, key=lambda x: x[0])
    falla = max(corridas, key=lambda x: x[0])
    volcar("exito", *exito)
    volcar("falla", *falla)

    # seguridad: el episodio más pequeño (presupuesto puede superar sus campos)
    seg = min(episodios, key=lambda ne: ne[1].n_campos)
    tr = []
    rep = AgenteVoI(presupuesto=presupuesto, umbral_detencion=0.0).ejecutar(
        seg[1], np.random.default_rng(777), traza=tr)
    viol = seguridad.verificar_limites(tr, rep, seg[1], presupuesto)
    volcar("seguridad", metricas_episodio(rep, seg[1])["err_hotspot_idx"], seg[0], seg[1], rep, tr,
           extra={"n_campos": seg[1].n_campos, "violaciones": viol})


def guardar_trazas_episodios(episodios, presupuestos, n_semillas: int, destino: Path,
                             semilla_base: int = experimento.SEMILLA_BASE) -> list:
    """Guarda la traza del agente en cada episodio reservado (paciente x semilla x presupuesto).

    Usa exactamente la misma semilla que `experimento.correr_metodos`
    (semilla_base + índice_paciente*100 + s), de modo que cada traza corresponde a una fila de la
    tabla principal. Junto a la traza se guarda el error de la grilla fija en el mismo episodio
    (mismo par de la prueba de agencia). Devuelve las filas del índice."""
    indice = []
    for B in presupuestos:
        carpeta = destino / f"B{B}"
        carpeta.mkdir(parents=True, exist_ok=True)
        for ep_idx, (nombre, epi) in enumerate(episodios):
            pid = nombre.rsplit(".", 1)[0]
            for s in range(n_semillas):
                semilla = semilla_base + ep_idx * 100 + s
                tr = []
                rep = AgenteVoI(presupuesto=B, umbral_detencion=0.0).ejecutar(
                    epi, np.random.default_rng(semilla), traza=tr)
                met = metricas_episodio(rep, epi)
                met_g = metricas_episodio(baseline_grilla(epi, np.random.default_rng(semilla), B), epi)
                i_v, rc_v, idx_v = epi.hotspot()
                doc = {"episodio": pid, "presupuesto": B, "semilla": semilla,
                       "hotspot_verdadero": {"isla": i_v, "fila": rc_v[0], "col": rc_v[1],
                                             "indice": round(idx_v, 4)},
                       "reporte": _serializable(rep),
                       "err_hotspot_idx": round(met["err_hotspot_idx"], 4),
                       "acierto_isla": met["acierto_isla"],
                       "err_hotspot_idx_grilla_mismo_episodio": round(met_g["err_hotspot_idx"], 4),
                       "pasos": tr}
                archivo = carpeta / f"{pid}_s{s}.json"
                archivo.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
                indice.append({"presupuesto": B, "episodio": pid, "semilla": semilla,
                               "archivo": archivo.relative_to(destino.parent).as_posix(),
                               "err_hotspot_agente": round(met["err_hotspot_idx"], 4),
                               "err_hotspot_grilla": round(met_g["err_hotspot_idx"], 4),
                               "acierto_isla": met["acierto_isla"]})
    with open(destino / "indice.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(indice[0]))
        w.writeheader(); w.writerows(indice)
    return indice


def _serializable(rep: dict) -> dict:
    out = dict(rep)
    i, rc = rep["hotspot_estimado"]
    out["hotspot_estimado"] = [i, list(rc) if rc is not None else None]
    return out


def escribir_seguridad(filas, ruta: Path) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["escenario", "observaciones", "n_violaciones", "violaciones"])
        for f in filas:
            w.writerow([f["escenario"], f["observaciones"], len(f["violaciones"]),
                        "; ".join(v["limite"] for v in f["violaciones"]) or "ninguna"])


def main() -> None:
    ap = argparse.ArgumentParser(description="Reproduce la tabla principal del agente Ki-67.")
    ap.add_argument("--data", required=True,
                    help="Carpeta o .zip con los CSV de etiquetas Ki-67 de IHC4BC.")
    ap.add_argument("--presupuestos", type=int, nargs="+", default=[20, 40, 60])
    ap.add_argument("--semillas", type=int, default=5)
    args = ap.parse_args()

    (BASE / "results").mkdir(exist_ok=True)
    (BASE / "traces").mkdir(exist_ok=True)

    print("Seleccionando episodios (campos>=150, hotspot>=10%)...")
    eps = experimento.seleccionar_episodios(args.data)
    nombres = [n for n, _ in eps]
    dev, res = experimento.particion_reservada(nombres)
    eps_res = [(n, e) for (n, e) in eps if n in set(res)]
    print(f"  {len(eps)} episodios | {len(dev)} desarrollo | {len(res)} reservados (held-out)")

    print("Corriendo el barrido de presupuesto en el conjunto reservado...")
    resultados = experimento.barrido_presupuesto(eps_res, presupuestos=tuple(args.presupuestos),
                                                 n_semillas=args.semillas)
    escribir_tabla(resultados, BASE / "results" / "tabla_principal.csv")
    escribir_agencia(resultados, BASE / "results" / "agencia.csv")
    guardar_trazas(eps_res, max(args.presupuestos), BASE / "traces")
    n_tr = len(guardar_trazas_episodios(eps_res, args.presupuestos, args.semillas,
                                        BASE / "traces" / "episodios"))
    print(f"  {n_tr} trazas de episodios guardadas en traces/episodios/")
    escribir_seguridad(seguridad.probar_seguridad(eps, presupuesto=max(args.presupuestos)),
                       BASE / "results" / "seguridad.csv")

    # resumen en pantalla
    print("\n=== TABLA PRINCIPAL (conjunto reservado) ===")
    for B, r in resultados.items():
        s, a = r["resumen"], r["agencia"]
        print(f"\nPresupuesto B={B}")
        print(f"  {'metodo':<10}{'err_hotspot%':>13}{'acierto_isla%':>14}{'acierto_grado%':>15}")
        for m in METODOS:
            mm = s[m]
            print(f"  {m:<10}{mm['err_hotspot_idx'][0]*100:>12.1f}"
                  f"{mm['acierto_isla'][0]*100:>13.0f}{mm['acierto_grado'][0]*100:>14.0f}")
        sig = "SIGNIFICATIVA" if a["p_value"] < 0.05 else "no significativa"
        print(f"  Prueba de agencia (agente<grilla): p={a['p_value']:.4g} -> {sig}")
    print(f"\nArchivos escritos en {BASE/'results'} y {BASE/'traces'}.")


if __name__ == "__main__":
    main()
