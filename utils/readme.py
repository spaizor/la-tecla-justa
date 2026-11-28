"""Localiza y lee el `README.md` para mostrarlo desde la interfaz."""

from __future__ import annotations

import sys
from pathlib import Path

from utils.paths import APP_DIR

README_FILE = "README.md"


def readme_path() -> Path | None:
    """Busca el README junto al ejecutable, dentro del .exe o en el proyecto."""
    candidates = (
        APP_DIR / README_FILE,
        Path(getattr(sys, "_MEIPASS", APP_DIR)) / README_FILE,
        Path(__file__).resolve().parents[1] / README_FILE,
        Path(README_FILE),
    )
    return next((path for path in candidates if path.exists()), None)


def read_readme() -> str:
    """Devuelve el contenido del README, o el motivo de no haberlo leido."""
    path = readme_path()
    if path is None:
        return "No se ha encontrado el archivo README.md."
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        return f"No se pudo leer README.md: {exc}"
