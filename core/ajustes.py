"""Ajustes del jugador en `ajustes.json`: el objetivo y las frases ya salidas.

Las frases vistas son cosa de `core/sorteo.py`; aqui solo vive el objetivo y
la lectura y escritura del fichero.

Es el unico fichero de ajustes del juego y lo escribe el programa, no la mano,
asi que la lectura es defensiva sin mas: un fichero que falta o no se entiende
es un juego sin objetivo y sin frases vistas. Aqui no se aparta como `.bak` lo
ilegible, a diferencia del historial: lo unico que se pierde es un par de
numeros que se vuelven a escribir en un momento y alguna frase repetida.

El fichero es un diccionario para que cada ajuste toque solo su clave y deje el
resto: `with_goal` y `with_seen` hacen eso, y quien escribe relee antes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from core.ficheros import write_json_atomic

GOAL_KEY = "objetivo"
# Limites de lo que se acepta como objetivo. Por arriba, nadie teclea a 300 ppm
# y un 0 o un negativo serian un objetivo cumplido siempre.
GOAL_PPM_RANGE = (1.0, 300.0)
GOAL_ACCURACY_RANGE = (1.0, 100.0)


@dataclass(frozen=True)
class Goal:
    """Objetivo de una partida: ritmo y precision, los dos a la vez."""

    ppm: float
    accuracy: float


def valid_goal(ppm: float, accuracy: float) -> bool:
    """Indica si los dos valores caen dentro de lo que se acepta."""
    return (
        GOAL_PPM_RANGE[0] <= ppm <= GOAL_PPM_RANGE[1]
        and GOAL_ACCURACY_RANGE[0] <= accuracy <= GOAL_ACCURACY_RANGE[1]
    )


def read_settings(path: Path) -> dict:
    """Lee los ajustes. Un fichero que falta o no se entiende da `{}`."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_settings(path: Path, settings: dict) -> None:
    """Guarda los ajustes de forma atomica."""
    write_json_atomic(path, settings)


def goal_from_settings(settings: dict) -> Goal | None:
    """Objetivo guardado, o `None` si no hay o no es valido."""
    raw = settings.get(GOAL_KEY)
    if not isinstance(raw, dict):
        return None
    try:
        ppm = float(raw.get("ppm"))
        accuracy = float(raw.get("precision"))
    except (TypeError, ValueError):
        return None
    if not valid_goal(ppm, accuracy):
        return None
    return Goal(ppm, accuracy)


def with_goal(settings: dict, goal: Goal | None) -> dict:
    """Copia de los ajustes con el objetivo puesto, o quitado si es `None`."""
    result = dict(settings)
    if goal is None:
        result.pop(GOAL_KEY, None)
    else:
        result[GOAL_KEY] = {"ppm": goal.ppm, "precision": goal.accuracy}
    return result
