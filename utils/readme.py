"""Localiza y lee el `README.md` para mostrarlo desde la interfaz."""

from __future__ import annotations

from utils.paths import resource_path

README_FILE = "README.md"
# Los enlaces a otros ficheros del proyecto (la licencia, las capturas) se abren
# en GitHub: junto al `.exe` no estan.
REPO_FILES_URL = "https://github.com/spaizor/la-tecla-justa/blob/main/"


def link_url(target: str) -> str:
    """Direccion web de un enlace del README, sea completa o relativa."""
    return target if target.startswith(("https://", "http://")) else REPO_FILES_URL + target


def read_readme() -> str:
    """Devuelve el contenido del README, o el motivo de no haberlo leido."""
    path = resource_path(README_FILE)
    if path is None:
        return "No se ha encontrado el archivo README.md."
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return f"No se pudo leer README.md: {exc}"
