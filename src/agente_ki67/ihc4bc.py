"""Cargador del entorno desde IHC4BC (solo Ki-67): CSV de etiquetas -> Episodio con islas.
Fuente de datos: Akbarnejad et al. (2023), arXiv:2308.01982; https://ihc4bc.github.io/.
Licencia de los datos: CC BY-NC-SA 4.0.
"""
from __future__ import annotations
import io
import zipfile
from pathlib import Path

import numpy as np

from .entorno import Isla, Episodio

# DAB promedio del núcleo > UMBRAL_KI67  =>  núcleo positivo (clase 1+ del dataset)
UMBRAL_KI67 = 0.35


def _parse_file_image(fname: str) -> tuple[int, int, int]:
    """'Patient_0_1010/Subregion_7/0_1010_7_2_3.png' -> (subregion=7, fila=2, col=3)."""
    partes = fname.strip().split("/")
    sub = partes[1] if len(partes) >= 2 else "Subregion_0"
    sub_idx = int(sub.split("_")[-1])
    base = partes[-1].rsplit(".", 1)[0]          # '0_1010_7_2_3'
    toks = base.split("_")                        # xxx, caseid, reg, fila, col
    fila, col = int(toks[-2]), int(toks[-1])
    return sub_idx, fila, col


def _procesar(lineas, umbral: float, usar_flags: tuple[str, ...]) -> dict:
    """Agrupa las filas por subregión: {sub_idx: {(fila, col): (p_true, celularidad)}}."""
    datos: dict[int, dict] = {}
    primera = True
    for linea in lineas:
        if primera:                               # salta la cabecera
            primera = False
            continue
        partes = linea.rstrip("\n").split(",")
        if len(partes) < 3:
            continue
        flag = partes[1]
        if flag not in usar_flags:
            continue
        celularidad = int(partes[2])
        if celularidad <= 0:
            continue
        if flag == "0":
            positivos = 0                         # etiqueta forzada a 0 por el anotador
        else:
            positivos = sum(1 for x in partes[3:] if x and float(x) > umbral)
        sub_idx, fila, col = _parse_file_image(partes[0])
        p = min(1.0, positivos / celularidad)
        datos.setdefault(sub_idx, {})[(fila, col)] = (p, celularidad)
    return datos


def _islas_desde_datos(datos: dict) -> list[Isla]:
    islas = []
    for sub_idx in sorted(datos):
        celdas = datos[sub_idx]
        H = max(r for (r, c) in celdas) + 1
        W = max(c for (r, c) in celdas) + 1
        p_true = np.zeros((H, W))
        cel = np.zeros((H, W))
        for (r, c), (p, m) in celdas.items():
            p_true[r, c] = p
            cel[r, c] = m
        islas.append(Isla(idx=sub_idx, p_true=p_true, celularidad=cel))
    return islas


def cargar_episodio(origen, nombre_csv: str, umbral: float = UMBRAL_KI67,
                    usar_flags: tuple[str, ...] = ("a", "0")) -> Episodio:
    """Construye el Episodio de un paciente desde su CSV."""
    if str(origen).lower().endswith(".zip"):
        with zipfile.ZipFile(origen) as z:
            interno = next(n for n in z.namelist() if n.endswith(nombre_csv))
            with z.open(interno) as raw:
                datos = _procesar(io.TextIOWrapper(raw, encoding="utf-8"), umbral, usar_flags)
    else:
        with open(Path(origen) / nombre_csv, encoding="utf-8") as fh:
            datos = _procesar(fh, umbral, usar_flags)
    return Episodio(pid=nombre_csv.rsplit(".", 1)[0], islas=_islas_desde_datos(datos))


def listar_pacientes(origen) -> list[str]:
    """Lista los nombres de CSV de paciente (p. ej. 'Patient_0_1010.csv') en el zip o carpeta."""
    if str(origen).lower().endswith(".zip"):
        with zipfile.ZipFile(origen) as z:
            return sorted({Path(n).name for n in z.namelist() if n.endswith(".csv")})
    return sorted(p.name for p in Path(origen).glob("*.csv"))
