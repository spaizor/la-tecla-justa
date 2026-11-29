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


def resource_path(name: str) -> Path | None:
    """Busca un fichero que viaja con el programa, o `None` si no esta.

    Primero junto al ejecutable y despues dentro del `.exe`, que es donde
    PyInstaller deja lo declarado en los `datas` del `.spec`.
    """
    candidates = (APP_DIR / name, Path(getattr(sys, "_MEIPASS", APP_DIR)) / name)
    return next((path for path in candidates if path.exists()), None)


def can_write(folder: Path) -> bool:
    """Indica si se puede escribir en una carpeta, probandolo de verdad.

    Se prueba con un fichero propio y no con `os.access`, que en Windows no mira
    los permisos de la carpeta, ni con `tempfile`, que sin permiso reintenta sin
    parar.
    """
    probe = folder / "prueba_escritura.tmp"
    try:
        probe.write_bytes(b"")
        probe.unlink()
    except OSError:
        return False
    return True
