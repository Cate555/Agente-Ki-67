"""Pruebas unitarias de la creencia Beta-Binomial + IDW.

Usan un episodio sintético pequeño (verdad conocida) para que sean deterministas y no dependan
"""

import numpy as np

from agente_ki67.entorno import Isla, Episodio, observar_campo
from agente_ki67.creencia import Creencia


def _episodio_sintetico() -> Episodio:
    # Isla 0 (2x2): un campo caliente (p=0.80) entre fríos (0.05). Isla 1 (1x3): toda fría.
    p0 = np.array([[0.05, 0.05], [0.05, 0.80]])
    c0 = np.full((2, 2), 1000.0)
    p1 = np.array([[0.02, 0.03, 0.04]])
    c1 = np.full((1, 3), 1000.0)
    return Episodio("sint", [Isla(0, p0, c0), Isla(1, p1, c1)])


def test_posterior_converge_al_verdadero():
    epi = _episodio_sintetico()
    cre = Creencia(epi)
    rng = np.random.default_rng(0)
    hot = (0, 1, 1)                      # campo caliente, p = 0.80
    for _ in range(50):
        cre.actualizar(hot, *observar_campo(epi, hot, rng))
    assert abs(cre.media_posterior(hot) - 0.80) < 0.05
    assert cre.std_posterior(hot) < 0.02        # la incertidumbre baja con las muestras


def test_hotspot_estimado_encuentra_el_caliente():
    epi = _episodio_sintetico()
    cre = Creencia(epi)
    rng = np.random.default_rng(1)
    for campo in epi.campos():                  # una observación por campo
        cre.actualizar(campo, *observar_campo(epi, campo, rng))
    i, rc, idx = cre.hotspot_estimado()
    assert (i, rc) == (0, (1, 1))
    assert idx > 0.5


def test_idw_rellena_no_vistos():
    epi = _episodio_sintetico()
    cre = Creencia(epi)
    rng = np.random.default_rng(2)
    cre.actualizar((0, 0, 0), *observar_campo(epi, (0, 0, 0), rng))
    mapa = cre.mapa_estimado_isla(0)
    assert mapa.shape == (2, 2)
    assert np.all(np.isfinite(mapa))            # los no vistos quedan interpolados


def test_isla_sin_datos_usa_prior():
    epi = _episodio_sintetico()
    cre = Creencia(epi)
    mapa = cre.mapa_estimado_isla(1)            # isla 1 sin observaciones
    prior_media = cre.prior_a / (cre.prior_a + cre.prior_b)
    assert np.allclose(mapa, prior_media)       # sin datos -> media del prior informativo
