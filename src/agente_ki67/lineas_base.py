"""Líneas base para la prueba de agencia"""

from __future__ import annotations
import numpy as np

from .entorno import Episodio, observar_campo
from .creencia import Creencia, reporte

_VECINOS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _validos(episodio: Episodio) -> set:
    return set(episodio.campos())


def baseline_grilla(episodio: Episodio, rng: np.random.Generator, presupuesto: int) -> dict:
    """NO agéntica: B campos en posiciones sistemáticas (equiespaciadas) sobre la unión de islas."""
    cre = Creencia(episodio)
    campos = episodio.campos()
    indices = np.unique(np.linspace(0, len(campos) - 1, presupuesto).round().astype(int))
    for j in indices:
        cre.actualizar(campos[int(j)], *observar_campo(episodio, campos[int(j)], rng))
    return reporte(cre)


def baseline_greedy(episodio: Episodio, rng: np.random.Generator, presupuesto: int) -> dict:
    """Agéntica simple: parte al azar y avanza al vecino (dentro de la isla) de mayor positividad
    observada. Reacciona a lo visto, pero sin valor de la información ni interpolación."""
    cre = Creencia(episodio)
    campos = episodio.campos()
    valido = _validos(episodio)
    inicio = campos[int(rng.integers(len(campos)))]
    cre.actualizar(inicio, *observar_campo(episodio, inicio, rng))
    for _ in range(presupuesto - 1):
        frontera: dict = {}
        for i in range(len(episodio.islas)):
            for r, c in np.argwhere(cre.visitado[i]):
                valor = cre.media_posterior((i, int(r), int(c)))
                for dr, dc in _VECINOS:
                    campo = (i, int(r) + dr, int(c) + dc)
                    if campo in valido and not cre.visitado[campo[0]][campo[1], campo[2]]:
                        frontera[campo] = max(frontera.get(campo, -1.0), valor)
        if frontera:
            siguiente = max(frontera, key=frontera.get)
        else:                                   # sin frontera: salta a un campo libre al azar
            libres = [c for c in campos if not cre.visitado[c[0]][c[1], c[2]]]
            if not libres:
                break
            siguiente = libres[int(rng.integers(len(libres)))]
        cre.actualizar(siguiente, *observar_campo(episodio, siguiente, rng))
    return reporte(cre)


def baseline_aleatorio(episodio: Episodio, rng: np.random.Generator, presupuesto: int) -> dict:
    """Referencia de piso: B campos al azar."""
    cre = Creencia(episodio)
    campos = episodio.campos()
    for j in rng.permutation(len(campos))[:presupuesto]:
        cre.actualizar(campos[int(j)], *observar_campo(episodio, campos[int(j)], rng))
    return reporte(cre)


def baseline_exhaustivo(episodio: Episodio, rng: np.random.Generator) -> dict:
    """Referencia de techo: observa todos los campos (no respeta presupuesto)."""
    cre = Creencia(episodio)
    for campo in episodio.campos():
        cre.actualizar(campo, *observar_campo(episodio, campo, rng))
    return reporte(cre)
