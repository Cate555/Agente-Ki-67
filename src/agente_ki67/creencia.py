"""Estado interno: creencia espacial (posteriores Beta por campo + interpolación IDW)"""

from __future__ import annotations
import numpy as np

from .entorno import Episodio, MIN_CELULAS_HOTSPOT


class Creencia:
    """Creencia del agente sobre la positividad Ki-67 por campo, por isla."""

    def __init__(self, episodio: Episodio, prior_a: float = 1.0, prior_b: float = 11.0):
        # Prior informativo Beta(1, 11): media ~0.08. El Ki-67 suele ser bajo, así un campo no
        # visto se asume frío (no un hotspot de 50%). Con m=200 por observación, el prior (fuerza
        # ~12) se domina rápido donde sí hay datos.
        # Celularidad: estructura conocida (densidad celular visible). NO se copia p_true.
        self.celularidad = [isla.celularidad.copy() for isla in episodio.islas]
        self.prior_a = prior_a
        self.prior_b = prior_b
        self.k_obs = [np.zeros(isla.shape) for isla in episodio.islas]
        self.m_obs = [np.zeros(isla.shape) for isla in episodio.islas]
        self.visitado = [np.zeros(isla.shape, dtype=bool) for isla in episodio.islas]

    # --- actualización ---
    def actualizar(self, campo: tuple[int, int, int], k: int, m: int) -> None:
        """Incorpora una observación (k positivos de m núcleos) en el campo (isla, fila, col)."""
        i, r, c = campo
        self.visitado[i][r, c] = True
        self.k_obs[i][r, c] += k
        self.m_obs[i][r, c] += m

    # --- posterior Beta por campo ---
    def media_posterior(self, campo: tuple[int, int, int]) -> float:
        i, r, c = campo
        a = self.prior_a + self.k_obs[i][r, c]
        b = self.prior_b + (self.m_obs[i][r, c] - self.k_obs[i][r, c])
        return a / (a + b)

    def std_posterior(self, campo: tuple[int, int, int]) -> float:
        """Desviación estándar del posterior Beta (incertidumbre del campo)."""
        i, r, c = campo
        a = self.prior_a + self.k_obs[i][r, c]
        b = self.prior_b + (self.m_obs[i][r, c] - self.k_obs[i][r, c])
        s = a + b
        return float(np.sqrt(a * b / (s * s * (s + 1.0))))

    # --- mapa estimado por isla (observados: posterior; no vistos: IDW dentro de la isla) ---
    def _media_arr(self, i: int) -> np.ndarray:
        """Media posterior por celda (prior donde no hay datos). Vectorizada."""
        a = self.prior_a + self.k_obs[i]
        b = self.prior_b + (self.m_obs[i] - self.k_obs[i])
        return a / (a + b)

    def _distancias2(self, coords, H, W) -> np.ndarray:
        """Matriz (H*W, V) de distancias² de cada celda a cada campo observado."""
        rr, cc = np.mgrid[0:H, 0:W]
        cells = np.stack([rr.ravel(), cc.ravel()], axis=1).astype(float)
        return ((cells[:, None, 0] - coords[None, :, 0]) ** 2 +
                (cells[:, None, 1] - coords[None, :, 1]) ** 2)

    def mapa_estimado_isla(self, i: int) -> np.ndarray:
        """Positividad estimada por campo (observados: posterior; no vistos: IDW). Vectorizada."""
        H, W = self.celularidad[i].shape
        vis = self.visitado[i]
        M = self._media_arr(i)
        coords = np.argwhere(vis)
        if len(coords) == 0:                           # isla sin datos: prior
            return np.full((H, W), self.prior_a / (self.prior_a + self.prior_b))
        vals = M[vis]                                  # (V,)
        w = 1.0 / (self._distancias2(coords, H, W) + 1.0)
        est = ((w @ vals) / w.sum(axis=1)).reshape(H, W)   # interpolación IDW
        est[vis] = M[vis]                              # celdas vistas: su posterior exacto
        return est

    def _prior_std(self) -> float:
        a, b = self.prior_a, self.prior_b
        s = a + b
        return float(np.sqrt(a * b / (s * s * (s + 1.0))))

    def incertidumbre_espacial_isla(self, i: int) -> np.ndarray:
        """Incertidumbre por campo que crece con la distancia a lo observado.
        """
        H, W = self.celularidad[i].shape
        vis = self.visitado[i]
        ps = self._prior_std()
        coords = np.argwhere(vis)
        if len(coords) == 0:
            return np.full((H, W), ps * 3.0)                 # isla sin explorar
        dmin = np.sqrt(self._distancias2(coords, H, W).min(axis=1)).reshape(H, W)
        out = ps * (1.0 + np.clip(dmin, 0, 4.0) / 2.0)       # crece con la distancia a lo observado
        a = self.prior_a + self.k_obs[i]
        b = self.prior_b + (self.m_obs[i] - self.k_obs[i])
        s = a + b
        std_post = np.sqrt(a * b / (s * s * (s + 1.0)))
        out[vis] = std_post[vis]                             # celdas vistas: std del posterior
        return out

    # --- lecturas de alto nivel ---
    def hotspot_estimado(self, min_celulas: int = MIN_CELULAS_HOTSPOT):
        """(isla, (fila, col), índice_estimado) del campo de mayor índice estimado con
        al menos `min_celulas` núcleos."""
        mejor = (-1, None, -1.0)
        for i in range(len(self.celularidad)):
            est = self.mapa_estimado_isla(i)
            mask = self.celularidad[i] >= min_celulas
            if not mask.any():
                continue
            flat = int(np.argmax(np.where(mask, est, -np.inf)))
            r, c = divmod(flat, est.shape[1])
            if est[r, c] > mejor[2]:
                mejor = (i, (r, c), float(est[r, c]))
        return mejor

    def desviacion_hotspot(self) -> float:
        """Incertidumbre (std del posterior Beta) en el campo que hoy es el hotspot estimado.
        Alta mientras el agente no haya observado esa zona; baja al muestrearla."""
        i, rc, _ = self.hotspot_estimado()
        if rc is None:
            return 1.0
        return self.std_posterior((i, rc[0], rc[1]))

    def indice_global(self) -> float:
        """Índice Ki-67 global estimado, ponderado por celularidad sobre todas las islas."""
        num = den = 0.0
        for i in range(len(self.celularidad)):
            est = self.mapa_estimado_isla(i)
            cel = self.celularidad[i]
            num += float(np.sum(est * cel))
            den += float(np.sum(cel))
        return num / den if den > 0 else 0.0


def reporte(cre: "Creencia") -> dict:
    """Reporte estándar a partir de una creencia (lo usan el agente y las líneas base)."""
    i, rc, idx = cre.hotspot_estimado()
    return {
        "indice_hotspot_estimado": float(idx),
        "hotspot_estimado": (i, rc),
        "indice_global_estimado": float(cre.indice_global()),
        "observaciones": int(sum(int(v.sum()) for v in cre.visitado)),
        "desviacion_final": float(cre.desviacion_hotspot()),
    }
