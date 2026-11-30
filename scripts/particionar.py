"""Paso 1: sorteo único de la partición"""

from __future__ import annotations
import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))

from agente_ki67 import experimento, particion       # noqa: E402

SHA_DATOS = "ecff4fb96246c4890603323f06a39b13fccb43f0de32180c9649021744cd5cfa"


def main() -> None:
    ap = argparse.ArgumentParser(description="Sorteo único de la partición.")
    ap.add_argument("--data", required=True, help=".zip con los CSV de etiquetas Ki-67")
    args = ap.parse_args()

    salida = BASE / "config" / "particion.json"
    if salida.exists():
        sys.exit("El sorteo ya se hizo (config/particion.json existe) y no se repite.")
    if hashlib.sha256(Path(args.data).read_bytes()).hexdigest() != SHA_DATOS:
        sys.exit("El archivo de datos no coincide con el del protocolo.")
    nombres = experimento.seleccionar_pacientes(args.data)
    if len(nombres) != 24:
        sys.exit(f"Se esperaban 24 pacientes y hay {len(nombres)}.")

    desarrollo, reservados = particion.sortear(nombres, particion.SEMILLA_PARTICION)
    salida.parent.mkdir(exist_ok=True)
    salida.write_text(json.dumps({
        "semilla": particion.SEMILLA_PARTICION,
        "fecha_sorteo": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256_protocolo": hashlib.sha256((BASE / "PROTOCOLO.md").read_bytes()).hexdigest(),
        "sha256_datos": SHA_DATOS,
        "probados_en_diseno": sorted(particion.PROBADOS),
        "desarrollo": desarrollo, "reservados": reservados,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    with zipfile.ZipFile(args.data) as z:
        rutas = {Path(n).name: n for n in z.namelist() if n.endswith(".csv")}
        textos = {n: z.read(rutas[n]).decode("utf-8") for n in nombres}
    particion.verificar_sin_repetidos({n: textos[n] for n in desarrollo},
                                      {n: textos[n] for n in reservados})
    print(f"Desarrollo ({len(desarrollo)}): {', '.join(desarrollo)}")
    print(f"Reservados ({len(reservados)}): {', '.join(reservados)}")
    print("Sin archivos, caseid, imágenes ni listas DAB en común.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
