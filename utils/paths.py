"""Rutas de la aplicacion, validas tambien dentro del .exe de PyInstaller."""

from __future__ import annotations

import sys
from pathlib import Path


def app_dir() -> Path:
    """Carpeta donde vive la aplicacion.

    Dentro del `.exe` hay dos carpetas distintas y no da igual cual se use: la
    del ejecutable, que persiste, y la temporal `_MEIxxxx` que PyInstaller
    descomprime y borra al cerrar. `Path(__file__)` apunta a la segunda, asi que
    el historial se perderia en cada partida.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


APP_DIR = app_dir()
HISTORY_PATH = APP_DIR / "historial_partidas.json"
SETTINGS_PATH = APP_DIR / "ajustes.json"
