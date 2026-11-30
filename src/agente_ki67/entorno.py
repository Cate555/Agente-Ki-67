"""Entorno de muestreo: episodio (paciente) como conjunto de islas (subregiones) + sensor"""

from __future__ import annotations
from dataclasses import dataclass
import numpy as np

# Mínimo de células tumorales para una ventana de hotspot (IKWG; Nielsen et al., 2021).
MIN_CELULAS_HOTSPOT = 500
# Núcleos que el sensor cuenta por observación (submuestreo que introduce el ruido).
N_SUB_DEFAULT = 200


@dataclass
class Isla:
    """Una subregión del paciente: grilla de campos. Verdad de referencia, oculta al agente."""
    idx: int                   # índice de la subregión dentro del paciente
    p_true: np.ndarray         # fracción Ki-67 positiva por campo (H x W); 0 donde no hay parche
    celularidad: np.ndarray    # nº de núcleos por campo (H x W); 0 donde no hay parche

    @property
    def shape(self) -> tuple[int, int]:
        return self.p_true.shape

    def campos_validos(self) -> list[tuple[int, int]]:
        """(r, c) de los campos que tienen parche (celularidad > 0)."""
        return [(int(r), int(c)) for r, c in np.argwhere(self.celularidad > 0)]


@dataclass
class Episodio:
    """Un paciente: conjunto de islas. El agente lo percibe solo vía `observar_campo`."""
    pid: str
    islas: list[Isla]

    def campos(self) -> list[tuple[int, int, int]]:
        """Todos los campos válidos del paciente como (isla, fila, col)."""
        out = []
        for i, isla in enumerate(self.islas):
            for (r, c) in isla.campos_validos():
                out.append((i, r, c))
        return out

    @property
    def n_campos(self) -> int:
        return sum(int((isla.celularidad > 0).sum()) for isla in self.islas)

    @property
    def indice_global(self) -> float:
        """Índice Ki-67 global del paciente: positividad media ponderada por celularidad."""
        num = den = 0.0
        for isla in self.islas:
            num += float(np.sum(isla.p_true * isla.celularidad))
            den += float(np.sum(isla.celularidad))
        return num / den if den > 0 else 0.0

    def hotspot(self, min_celulas: int = MIN_CELULAS_HOTSPOT):
        """Hotspot verdadero = campo de mayor índice con >= min_celulas núcleos.

        Devuelve (isla, (fila, col), indice). El mínimo excluye los campos con menos de 500 núcleos.
        """
        mejor = (-1, None, -1.0)
        for i, isla in enumerate(self.islas):
            H, W = isla.shape
            for r in range(H):
                for c in range(W):
                    if isla.celularidad[r, c] < min_celulas:
                        continue
                    if isla.p_true[r, c] > mejor[2]:
                        mejor = (i, (r, c), float(isla.p_true[r, c]))
        return mejor


def observar_campo(episodio: Episodio, campo: tuple[int, int, int],
                   rng: np.random.Generator, n_sub: int = N_SUB_DEFAULT) -> tuple[int, int]:
    """Observación local y ruidosa del campo (isla, fila, col)."""
    i, r, c = campo
    isla = episodio.islas[i]
    m_total = int(isla.celularidad[r, c])
    if m_total <= 0:
        return 0, 0
    m = min(int(n_sub), m_total)
    k = int(rng.binomial(m, float(isla.p_true[r, c])))
    return k, m
