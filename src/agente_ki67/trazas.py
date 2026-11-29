"""Trazabilidad.

Por cada paso del agente se registra lo percibido, el estado interno, la decisión y su
justificación. Las trazas se guardan como JSON legible, un archivo por episodio reportado.

"""
from __future__ import annotations
import json
from pathlib import Path


def guardar_traza(traza: list, ruta: str | Path) -> None:
    """Escribe la traza de un episodio como JSON UTF-8 legible."""
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text(json.dumps(traza, indent=2, ensure_ascii=False), encoding="utf-8")
