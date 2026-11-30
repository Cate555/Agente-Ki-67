"""Prueba de humo: el paquete se importa y expone su versión.

Se ampliará con pruebas unitarias por módulo (creencia, política, entorno, métricas,
seguridad) a medida que se implementen.
"""

import agente_ki67

def test_importa_paquete():
    assert agente_ki67.__version__
