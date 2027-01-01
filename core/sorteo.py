"""Sorteo de frases sin repeticion, como sacar cartas de una baraja.

Antes cada frase se elegia al azar entre todas las del nivel, evitando solo la
que acababa de salir. Con tres frases por partida, la paradoja del cumpleanos
hacia que en tres o cuatro partidas lo normal fuera ver alguna repetida, y como
el sorteo empezaba de cero en cada arranque, ni siquiera jugar mucho lo
arreglaba. Ahora una frase no vuelve a salir hasta que han salido todas las de
su bloque: es una vuelta, y al acabarla empieza otra.

Lo que ya ha salido se guarda por bloque (nivel y variante de tildes) como
indices de la tupla de `core/frases.py`, no como texto: son trescientos
numeros como mucho por bloque. Si se anaden o se quitan frases los indices se descuadran,
pero lo peor que pasa es que alguna se repita antes de tiempo en esa vuelta.

Las frases completadas son otra baraja aparte, la de la casilla «Solo frases
pendientes»: una frase terminada con la casilla activada y sin pasar de los
fallos permitidos se apunta aqui y deja de salir mientras la casilla siga activada. Se guardan igual,
por bloque y como indices, en otra clave de `ajustes.json`. Cuando se completan
todas las de un bloque se avisa y el bloque vuelve a empezar de cero.
"""

from __future__ import annotations

import random
from collections.abc import Sequence

SEEN_KEY = "frases_vistas"
DONE_KEY = "frases_completadas"


def deck_key(level: str, variant: str) -> str:
    """Clave del bloque en `ajustes.json`: `Facil|sin_tildes`."""
    return f"{level}|{variant}"


def pick_phrase(
    pool: Sequence[str],
    seen: frozenset[int],
    current: str = "",
    rng: random.Random | None = None,
    exclude: frozenset[int] = frozenset(),
) -> tuple[int, frozenset[int]]:
    """Indice de la siguiente frase y como quedan las vistas despues de sacarla.

    Se elige entre las que no han salido en esta vuelta. Cuando no queda
    ninguna empieza otra vuelta, pero sin repetir la que esta en pantalla: es
    la unica repeticion que se notaria seguro. Los indices que ya no existen
    (frases quitadas del modulo) se descartan sin mas.

    `exclude` son las frases que no pueden salir: las completadas, cuando la
    casilla de pendientes esta activada. Si lo excluye todo se ignora, para no
    quedarse sin frase; quien llama reinicia el bloque antes de llegar a eso.
    """
    rng = rng or random
    seen = frozenset(index for index in seen if 0 <= index < len(pool))
    available = [index for index in range(len(pool)) if index not in exclude] or list(range(len(pool)))
    fresh = [index for index in available if index not in seen and pool[index] != current]
    if not fresh:
        # Solo se olvidan las que podian salir: con la casilla de pendientes, las
        # completadas siguen vistas y al desmarcarla la vuelta sigue donde iba.
        seen = seen - frozenset(available)
        fresh = [index for index in available if pool[index] != current] or available
    index = rng.choice(fresh)
    return index, seen | {index}


def mark_done(done: frozenset[int], index: int, pool_size: int) -> tuple[frozenset[int], bool]:
    """Apunta una frase como completada y dice si con ella se ha acabado el bloque.

    Al completar todas el bloque vuelve a empezar: se devuelve vacio y `True`
    para que la ventana avise. Los indices que ya no existen no cuentan.
    """
    done = frozenset(item for item in done | {index} if 0 <= item < pool_size)
    if pool_size and len(done) >= pool_size:
        return frozenset(), True
    return done, False


def done_count(done: frozenset[int], pool_size: int) -> int:
    """Cuantas frases del bloque estan completadas, sin contar indices perdidos."""
    return sum(1 for item in done if 0 <= item < pool_size)


def seen_from_settings(settings: dict) -> dict[str, frozenset[int]]:
    """Frases vistas por bloque. Lo que no se entienda se lee como no visto."""
    return _decks_from(settings, SEEN_KEY)


def done_from_settings(settings: dict) -> dict[str, frozenset[int]]:
    """Frases completadas por bloque. Lo que no se entienda, como pendiente."""
    return _decks_from(settings, DONE_KEY)


def with_seen(settings: dict, decks: dict[str, frozenset[int]]) -> dict:
    """Copia de los ajustes con las frases vistas puestas. Deja el resto igual."""
    return _with_decks(settings, SEEN_KEY, decks)


def with_done(settings: dict, decks: dict[str, frozenset[int]]) -> dict:
    """Copia de los ajustes con las frases completadas puestas. Deja el resto igual."""
    return _with_decks(settings, DONE_KEY, decks)


def _decks_from(settings: dict, key: str) -> dict[str, frozenset[int]]:
    raw = settings.get(key)
    if not isinstance(raw, dict):
        return {}
    decks = {}
    for deck, indices in raw.items():
        if isinstance(indices, list):
            decks[str(deck)] = frozenset(item for item in indices if isinstance(item, int) and not isinstance(item, bool))
    return decks


def _with_decks(settings: dict, key: str, decks: dict[str, frozenset[int]]) -> dict:
    result = dict(settings)
    result[key] = {deck: sorted(indices) for deck, indices in sorted(decks.items())}
    return result
