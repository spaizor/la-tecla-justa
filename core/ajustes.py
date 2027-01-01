"""Ajustes del jugador en `ajustes.json`: objetivo, preferencias y frases salidas.

Las frases vistas son cosa de `core/sorteo.py`; aqui viven el objetivo, las
preferencias y la lectura y escritura del fichero.

Es el unico fichero de ajustes del juego y lo escribe el programa, no la mano,
asi que la lectura de cada valor es defensiva: lo que no se entiende se queda
como de serie. Pero el fichero entero **no se puede perder en silencio**: guarda
las frases completadas, que son semanas de juego. Si no se puede leer se aparta
como `.bak`, igual que el historial, en vez de escribir encima.

El fichero es un diccionario para que cada ajuste toque solo su clave y deje el
resto: `with_goal`, `with_style`, `with_preferences` y `with_seen` hacen eso, y quien escribe
relee antes con `settings_to_update`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.ficheros import quarantine_file, read_json, write_json_atomic
from core.frases import PHRASE_LEVELS

# Lo que se puede elegir en la pantalla de inicio. Vive aqui y no en la interfaz
# porque es tambien con lo que se comprueba lo guardado.
MODES = ("Frases", "Contrarreloj")
PHRASE_COUNTS = ("1", "3", "5", "10")
DURATIONS = ("30", "60", "120")
# Fallos que admite una frase para darse por completada. El primero es el de serie.
TOLERANCES = ("0", "1", "2", "3", "4", "5")

# Estilos de la ventana, con su nombre. El primero es el de serie.
STYLES = {"juguete": "Teclado de juguete", "recreativa": "Recreativa", "papel": "Cuento de papel"}

PREFERENCES_KEY = "preferencias"
STYLE_KEY = "estilo"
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


class UnreadableSettings(Exception):
    """El fichero de ajustes existe pero no se puede interpretar."""


def load_settings(path: Path) -> dict:
    """Lee los ajustes. Sin fichero da `{}`; si existe y no se entiende, levanta."""
    if not path.exists():
        return {}
    try:
        data = read_json(path)
    except (OSError, ValueError) as exc:
        raise UnreadableSettings(str(exc)) from exc
    if not isinstance(data, dict):
        raise UnreadableSettings("el fichero no contiene un diccionario de ajustes")
    return data


def read_settings(path: Path) -> dict:
    """Lectura solo para consultar: lo que falta o no se entiende da `{}`.

    Para volver a guardar hay que usar `settings_to_update`: escribir encima de
    un `{}` que viene de un fichero estropeado borraria lo que tuviera.
    """
    try:
        return load_settings(path)
    except UnreadableSettings:
        return {}


def settings_to_update(path: Path) -> dict:
    """Ajustes sobre los que escribir. Si estan estropeados, los aparta antes.

    Levanta `OSError` si no se pueden apartar: mejor no guardar que pisarlos.
    """
    try:
        return load_settings(path)
    except UnreadableSettings as exc:
        if quarantine_file(path) is None:
            raise OSError(f"ajustes ilegibles y sin poder apartarlos: {exc}") from exc
        return {}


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


@dataclass(frozen=True)
class Preferences:
    """Lo elegido en la ventana principal. Sin valores, lo que trae de serie.

    El nivel es la clave (`Facil`), no el nombre con tilde que se ensena.
    """

    mode: str = MODES[0]
    level: str = "Normal"
    phrase_count: str = "3"
    duration: str = "60"
    accents: bool = False
    pending: bool = False
    # Solo cuenta con `pending` marcada.
    tolerance: str = TOLERANCES[0]


def preferences_from_settings(settings: dict) -> Preferences:
    """Preferencias guardadas. Cada valor que no exista se queda en el de serie."""
    default = Preferences()
    raw = settings.get(PREFERENCES_KEY)
    if not isinstance(raw, dict):
        return default

    def choice(key: str, options: tuple[str, ...], fallback: str) -> str:
        value = str(raw.get(key))
        return value if value in options else fallback

    return Preferences(
        mode=choice("modo", MODES, default.mode),
        level=choice("nivel", PHRASE_LEVELS, default.level),
        phrase_count=choice("frases", PHRASE_COUNTS, default.phrase_count),
        duration=choice("duracion", DURATIONS, default.duration),
        accents=raw.get("tildes") is True,
        pending=raw.get("pendientes") is True,
        tolerance=choice("fallos", TOLERANCES, default.tolerance),
    )


def with_preferences(settings: dict, preferences: Preferences) -> dict:
    """Copia de los ajustes con las preferencias puestas. Deja el resto igual."""
    result = dict(settings)
    result[PREFERENCES_KEY] = {
        "modo": preferences.mode,
        "nivel": preferences.level,
        "frases": int(preferences.phrase_count),
        "duracion": int(preferences.duration),
        "tildes": preferences.accents,
        "pendientes": preferences.pending,
        "fallos": int(preferences.tolerance),
    }
    return result


def style_from_settings(settings: dict) -> str:
    """Estilo guardado. El de serie si no hay o no se conoce."""
    style = settings.get(STYLE_KEY)
    return style if isinstance(style, str) and style in STYLES else next(iter(STYLES))


def with_style(settings: dict, style: str) -> dict:
    """Copia de los ajustes con el estilo puesto. Va aparte de las preferencias: se guarda al elegirlo."""
    return {**settings, STYLE_KEY: style}
