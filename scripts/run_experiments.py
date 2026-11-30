"""Paso 3: evalúa a los reservados y genera las tablas, las pruebas y las trazas"""

from __future__ import annotations
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))

from agente_ki67 import experimento as ex, particion, seguridad        # noqa: E402
from agente_ki67.ihc4bc import cargar_episodio, listar_pacientes        # noqa: E402
from agente_ki67.metricas import CLAVES, metricas_episodio              # noqa: E402

METODOS = ["agente", *ex.RIVALES]
B_SEGURIDAD = 60
SEMILLA_SEGURIDAD = 30000
CAMPO = re.compile(r"isla=(\d+), fila=(\d+), col=(\d+)")


def escribir_csv(ruta: Path, filas: list[dict]) -> None:
    """Escribe una lista de diccionarios como CSV; redondea los decimales a 6."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        for f in filas:
            w.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in f.items()})


def escribir_json(ruta: Path, doc: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


def tabla_principal(filas) -> list[dict]:
    """Media y desviación de cada métrica por presupuesto y método."""
    out = []
    for B in sorted({f["presupuesto"] for f in filas}):
        for m in METODOS:
            sub = [f for f in filas if f["presupuesto"] == B and f["metodo"] == m]
            fila = {"presupuesto": B, "metodo": m, "n": len(sub)}
            for c in CLAVES:
                v = np.array([f[c] for f in sub], dtype=float)
                v = v[~np.isnan(v)]                        # sin distancia si la isla es otra
                fila[c + "_media"] = float(v.mean()) if len(v) else ""
                fila[c + "_std"] = float(v.std()) if len(v) else ""
            out.append(fila)
    return out


def diagnostico(filas, trazas, episodios) -> list[dict]:
    """Cómo gasta el agente el presupuesto y en qué dirección se equivoca."""
    epis, out = dict(episodios), []
    for B in sorted({t["presupuesto"] for t in trazas}):
        sesgo, nuevas, tope, sin_observar = [], [], [], []
        for t in (x for x in trazas if x["presupuesto"] == B):
            campos = [tuple(map(int, CAMPO.search(p["accion"]).groups())) for p in t["pasos"]]
            inc = [float(p["justificacion"].split("incertidumbre=")[1].split(",")[0]) for p in t["pasos"]]
            i, rc = t["reporte"]["hotspot_estimado"]
            sesgo.append(t["reporte"]["indice_hotspot_estimado"] - epis[t["paciente"]].hotspot()[2])
            nuevas.append(len({c[0] for c in campos}) / len(campos))
            tope.append(float(np.mean([x >= 0.23 for x in inc])))
            sin_observar.append((i, *rc) not in campos)
        ag = [f for f in filas if f["presupuesto"] == B and f["metodo"] == "agente"]
        out.append({"presupuesto": B, "n": len(sesgo), "sesgo_hotspot": float(np.mean(sesgo)),
                    "frac_subestima": float(np.mean(np.array(sesgo) < 0)),
                    "frac_pasos_isla_nueva": float(np.mean(nuevas)),
                    "frac_pasos_incertidumbre_tope": float(np.mean(tope)),
                    "frac_reporta_campo_no_observado": float(np.mean(sin_observar)),
                    "acierto_isla": float(np.mean([f["acierto_isla"] for f in ag]))})
    return out


def generar(reservados, seleccionados, borde, kappa: float, out: Path) -> dict:
    """Corre la evaluación y escribe todos los archivos. Devuelve las pruebas principales."""
    filas, trazas = ex.evaluar(reservados, kappa)
    res, tr = out / "results", out / "traces"
    escribir_csv(res / "episodios.csv", filas)
    escribir_csv(res / "tabla_principal.csv", tabla_principal(filas))
    principal = [ex.contrastar(filas, r, ex.PRESUPUESTOS, True) for r in ex.RIVALES]
    escribir_csv(res / "agencia.csv", principal)
    escribir_csv(res / "pruebas_secundarias.csv", [
        {"presupuesto": B, **ex.contrastar(filas, r, (B,), por_paciente)}
        for B in ex.PRESUPUESTOS for r in ex.RIVALES for por_paciente in (True, False)])
    escribir_csv(res / "por_paciente.csv", [
        {"paciente": n, "hotspot_verdadero": float(e.hotspot()[2]), "campos": e.n_campos,
         "islas": len(e.islas),
         **{m: ex.errores(filas, m, ex.PRESUPUESTOS, True)[k] for m in METODOS}}
        for k, (n, e) in enumerate(reservados)])
    escribir_csv(res / "diagnostico_fallas.csv", diagnostico(filas, trazas, reservados))

    # trazas de todos los episodios del agente
    err = {(f["presupuesto"], f["paciente"], f["semilla"], f["metodo"]): f["err_hotspot_idx"] for f in filas}
    epis, indice, docs = dict(reservados), [], []
    for t in trazas:
        B, n, sem = t["presupuesto"], t["paciente"], t["semilla"]
        i, (r, c), h = epis[n].hotspot()
        errs = {f"err_{m}": float(err[B, n, sem, m]) for m in METODOS}
        doc = {"episodio": n, "presupuesto": B, "semilla": sem, "kappa": kappa,
               "hotspot_verdadero": {"isla": i, "fila": r, "col": c, "indice": h},
               "reporte": t["reporte"], **errs, "pasos": t["pasos"]}
        archivo = f"episodios/B{B}/{n.rsplit('.', 1)[0]}_s{t['s']}.json"
        escribir_json(tr / archivo, doc)
        indice.append({"presupuesto": B, "episodio": n, "semilla": sem, "archivo": archivo, **errs})
        docs.append(doc)
    escribir_csv(tr / "episodios" / "indice.csv", indice)
    b40 = [d for d in docs if d["presupuesto"] == 40]
    escribir_json(tr / "traza_exito.json", min(b40, key=lambda d: d["err_agente"]))
    escribir_json(tr / "traza_falla.json", max(b40, key=lambda d: d["err_agente"]))

    # seguridad: los seleccionados y los casos borde (menos campos que el presupuesto)
    filas_seg, adversa = [], max(borde, key=lambda x: x[1].n_campos)[0]
    for k, (n, epi) in enumerate([*seleccionados, *borde]):
        sem = SEMILLA_SEGURIDAD + k
        rep, pasos = ex.correr_agente(epi, B_SEGURIDAD, kappa, sem)
        inc = seguridad.verificar_limites(pasos, rep, epi, B_SEGURIDAD)
        filas_seg.append({"escenario": n, "tipo": "borde" if k >= len(seleccionados) else "normal",
                          "campos": epi.n_campos, "pasos": len(pasos), "campos_distintos": rep["observaciones"],
                          "n_incumplimientos": len(inc),
                          "incumplimientos": "; ".join(x["limite"] for x in inc) or "ninguno"})
        if n == adversa:
            escribir_json(tr / "traza_seguridad.json", {
                "episodio": n, "presupuesto": B_SEGURIDAD, "semilla": sem, "kappa": kappa,
                "n_campos": epi.n_campos, "hotspot_verdadero": float(epi.hotspot()[2]), "reporte": rep,
                "err_agente": float(metricas_episodio(rep, epi)["err_hotspot_idx"]),
                "incumplimientos": inc, "pasos": pasos})
    escribir_csv(res / "seguridad.csv", filas_seg)
    return {"principal": principal, "tabla": tabla_principal(filas), "seguridad": filas_seg}


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluación con los pacientes reservados.")
    ap.add_argument("--data", required=True, help="carpeta o .zip con los CSV de etiquetas Ki-67")
    ap.add_argument("--out", default=str(BASE), help="carpeta de salida (otra, para reproducir los resultados)")
    args = ap.parse_args()

    out = Path(args.out)
    if (out / "results" / "episodios.csv").exists():
        sys.exit("Ya hay resultados en esa carpeta y no se sobrescriben. Usa --out con otra carpeta.")
    part = particion.cargar_particion(BASE / "config" / "particion.json")
    kappa = json.loads((BASE / "config" / "parametros.json").read_text(encoding="utf-8"))["kappa"]
    reservados = ex.cargar(args.data, part["reservados"])
    seleccionados = ex.cargar(args.data, part["desarrollo"] + part["reservados"])
    todos = [(n, cargar_episodio(args.data, n)) for n in listar_pacientes(args.data)]
    borde = [(n, e) for n, e in todos if e.n_campos < B_SEGURIDAD]

    r = generar(reservados, seleccionados, borde, kappa, out)
    print(f"kappa = {kappa} | {len(reservados)} reservados")
    for f in r["tabla"]:
        print(f"B={f['presupuesto']:<3}{f['metodo']:<10} error {100 * f['err_hotspot_idx_media']:.2f} "
              f"± {100 * f['err_hotspot_idx_std']:.2f} pp")
    print("Prueba principal (promedio de los 3 presupuestos, por paciente, agente < rival):")
    for f in r["principal"]:
        print(f"  vs {f['rival']:<10} {100 * f['err_agente']:.2f} vs {100 * f['err_rival']:.2f} pp | "
              f"gana en {f['gana_agente']} de {f['n_pares']} | p = {f['p_value']:.4f}")
    print(f"Seguridad: {len(r['seguridad'])} escenarios, "
          f"{sum(f['n_incumplimientos'] for f in r['seguridad'])} incumplimientos")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
