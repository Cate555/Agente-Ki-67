"""Deliberación: política de muestreo por valor de la información (VoI) + criterio de detención"""

from __future__ import annotations
from dataclasses import dataclass

import numpy as np

from .entorno import Episodio, observar_campo, N_SUB_DEFAULT
from .creencia import Creencia, reporte


@dataclass
class AgenteVoI:
    presupuesto: int = 20                    # máximo de observaciones (B)
    kappa: float = 2.0                       # peso de la exploración en el UCB
    umbral_detencion: float = 0.02           # para si la incertidumbre del hotspot baja de esto
    n_sub: int = N_SUB_DEFAULT               # núcleos contados por observación

    def ejecutar(self, episodio: Episodio, rng: np.random.Generator,
                 traza: list | None = None) -> dict:
        """Ciclo percibir → actualizar → deliberar → actuar hasta la detención."""
        cre = Creencia(episodio)
        campos = episodio.campos()
        for paso in range(self.presupuesto):
            if cre.desviacion_hotspot() < self.umbral_detencion:
                break                        # criterio de detención (certeza suficiente)
            campo, acq, motivo = self._seleccionar(cre, campos)
            k, m = observar_campo(episodio, campo, rng, self.n_sub)
            cre.actualizar(campo, k, m)
            if traza is not None:
                i, rc, hidx = cre.hotspot_estimado()
                traza.append({
                    "paso": paso,
                    "accion": f"observar_campo(isla={campo[0]}, fila={campo[1]}, col={campo[2]})",
                    "justificacion": motivo,
                    "valor_adquisicion": round(float(acq), 4),
                    "percepcion": {"positivos": k, "nucleos": m,
                                   "fraccion": round(k / m, 3) if m > 0 else None},
                    "estado_interno": {
                        "indice_hotspot_estimado": round(hidx, 4),
                        "desviacion_hotspot": round(cre.desviacion_hotspot(), 4),
                        "campos_observados": int(sum(int(v.sum()) for v in cre.visitado)),
                    },
                })
        return reporte(cre)

    def _seleccionar(self, cre: Creencia, campos):
        """Elige el campo de mayor UCB. Devuelve (campo, valor, justificación).

        UCB = media estimada (IDW dentro de la isla) + kappa * incertidumbre ESPACIAL (crece con
        la distancia a lo observado → cubre las islas antes de explotar).
        """
        mejor, mejor_acq, motivo = None, -1e18, ""
        for i in range(len(cre.celularidad)):
            media = cre.mapa_estimado_isla(i)
            inc = cre.incertidumbre_espacial_isla(i)
            acq = media + self.kappa * inc
            mask = cre.celularidad[i] > 0                 # solo campos con tejido
            if not mask.any():
                continue
            flat = int(np.argmax(np.where(mask, acq, -np.inf)))
            r, c = divmod(flat, acq.shape[1])
            if acq[r, c] > mejor_acq:
                mejor_acq, mejor = float(acq[r, c]), (i, r, c)
                motivo = (f"media={media[r, c]:.2f}, incertidumbre={inc[r, c]:.2f}, "
                          f"ucb={acq[r, c]:.2f}")
        return mejor, mejor_acq, motivo
