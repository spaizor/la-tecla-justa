"""Localiza y lee el `README.md` para mostrarlo desde la interfaz."""

from __future__ import annotations

from utils.paths import resource_path

README_FILE = "README.md"


def read_readme() -> str:
    """Devuelve el contenido del README, o el motivo de no haberlo leido."""
    path = resource_path(README_FILE)
    if path is None:
        return "No se ha encontrado el archivo README.md."
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return f"No se pudo leer README.md: {exc}"
