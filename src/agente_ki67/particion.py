"""Partición de los pacientes en desarrollo y reservados (PROTOCOLO.md, sección 2)"""

from __future__ import annotations
import hashlib
import json
from pathlib import Path

import numpy as np

SEMILLA_PARTICION = 20261130
N_RESERVADOS = 8

# Pacientes usados en las pruebas de diseño del 16-nov: siempre van a desarrollo.
PROBADOS = tuple(f"Patient_{p}.csv" for p in (
    "14_15010", "39_40010", "43_44010", "8_9010", "1_2010", "37_38010", "41_42010", "24_25010"))


def caseid(nombre: str) -> str:
    """Identificador único del paciente: 'Patient_1_2010.csv' -> '2010'."""
    return nombre.rsplit(".", 1)[0].split("_")[-1]


def sortear(nombres, semilla: int, probados=PROBADOS, n_reservados: int = N_RESERVADOS):
    """Devuelve (desarrollo, reservados). Los reservados se sortean solo entre los no probados."""
    if not set(probados) <= set(nombres):
        raise ValueError("falta alguno de los pacientes ya probados")
    if len({caseid(n) for n in nombres}) != len(nombres):
        raise ValueError("hay caseid repetidos")
    libres = sorted(set(nombres) - set(probados))
    orden = np.random.default_rng(semilla).permutation(len(libres))
    corte = len(libres) - n_reservados
    reservados = sorted(libres[i] for i in orden[corte:])
    desarrollo = sorted(set(nombres) - set(reservados))
    return desarrollo, reservados


def _contenido(texto: str) -> tuple[set, set]:
    """Imágenes y huellas de las listas DAB (20 valores o más) de un CSV."""
    imagenes, listas = set(), set()
    for linea in texto.splitlines()[1:]:
        partes = linea.split(",")
        if len(partes) < 3:
            continue
        imagenes.add(partes[0])
        dab = [x for x in partes[3:] if x]
        if len(dab) >= 20:
            listas.add(hashlib.md5(",".join(dab).encode()).hexdigest())
    return imagenes, listas


def verificar_sin_repetidos(desarrollo: dict, reservados: dict) -> None:
    """Falla si los grupos comparten archivos, caseid, imágenes o listas DAB. {archivo: texto}"""
    if set(desarrollo) & set(reservados):
        raise ValueError("hay archivos en ambos grupos")
    if {caseid(n) for n in desarrollo} & {caseid(n) for n in reservados}:
        raise ValueError("hay caseid en ambos grupos")
    a = [_contenido(t) for t in desarrollo.values()]
    b = [_contenido(t) for t in reservados.values()]
    for k, que in enumerate(("imágenes", "listas DAB")):
        if set().union(*(x[k] for x in a)) & set().union(*(x[k] for x in b)):
            raise ValueError(f"hay {que} en ambos grupos")


def cargar_particion(ruta) -> dict:
    """Lee la partición guardada y comprueba que ningún paciente probado esté reservado."""
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if set(d["desarrollo"]) & set(d["reservados"]) or set(PROBADOS) & set(d["reservados"]):
        raise ValueError("la partición guardada no es válida")
    return d
