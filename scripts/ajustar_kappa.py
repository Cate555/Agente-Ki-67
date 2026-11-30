"""Paso 2: elige kappa solo con los pacientes de desarrollo y lo deja fijo."""

from __future__ import annotations
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))

from agente_ki67 import experimento, particion       # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Ajuste de kappa con los pacientes de desarrollo.")
    ap.add_argument("--data", required=True, help="carpeta o .zip con los CSV de etiquetas Ki-67")
    ap.add_argument("--out", default=str(BASE), help="carpeta de salida (otra, para reproducir el ajuste)")
    args = ap.parse_args()

    out = Path(args.out)
    parametros, tabla = out / "config" / "parametros.json", out / "results" / "ajuste_kappa.csv"
    if parametros.exists() or tabla.exists():
        sys.exit("kappa ya está fijado y no se vuelve a ajustar. Para reproducirlo, usa --out con otra carpeta.")
    desarrollo = particion.cargar_particion(BASE / "config" / "particion.json")["desarrollo"]
    kappa, filas = experimento.ajustar_kappa(experimento.cargar(args.data, desarrollo))

    for ruta in (parametros, tabla):
        ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(tabla, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows({**f, "err_hotspot_idx": round(f["err_hotspot_idx"], 6)} for f in filas)
    parametros.write_text(json.dumps({
        "kappa": kappa, "pacientes_de_ajuste": desarrollo,
        "fecha_ajuste": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    for k in experimento.KAPPAS:
        err = 100 * np.mean([f["err_hotspot_idx"] for f in filas if f["kappa"] == k])
        print(f"kappa = {k}: error medio {err:.3f} pp{'  <- elegido' if k == kappa else ''}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
