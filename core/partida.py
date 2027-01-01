"""Una partida en marcha: que frases salen, el recuento y el resultado.

No sabe nada de la ventana. La pagina lleva lo que tiene que verse al momento
(pintar la frase, el crono, los destellos) y manda aqui, frase a frase, las
teclas pulsadas: se repasan con `SessionTally`, asi que lo que se guarda sale
siempre de las mismas reglas y no de un recuento hecho en la pagina.
"""

from __future__ import annotations

import random
from collections.abc import Iterable

from core.ajustes import MODES, Preferences
from core.frases import phrase_variant, phrases_for
from core.metricas import (
    SessionResult,
    SessionTally,
    accuracy_percent,
    is_typing_char,
    session_is_complete,
    words_per_minute,
)
from core.sorteo import deck_key, mark_done, pick_phrase

Decks = dict[str, frozenset[int]]


class GameSession:
    """Partida con sus ajustes fijados al empezar.

    `seen` y `done` son las frases salidas y completadas por bloque. Se
    actualizan en el sitio, para que quien llama las guarde al terminar.
    """

    def __init__(self, preferences: Preferences, seen: Decks, done: Decks, rng: random.Random | None = None) -> None:
        self.preferences = preferences
        self.seen = seen
        self.done = done
        self.rng = rng
        self.timed = preferences.mode == MODES[1]
        # Frases elegidas, o segundos en contrarreloj.
        self.length = int(preferences.duration if self.timed else preferences.phrase_count)
        self.pool = phrases_for(preferences.level, preferences.accents)
        self.deck = deck_key(preferences.level, phrase_variant(preferences.accents))
        self.tally = SessionTally()
        # Frases que se han dado por completadas en esta partida.
        self.marked = 0
        # Se ha completado el bloque entero durante la partida.
        self.block_finished = False
        self.index = -1
        self.phrase = ""
        self._draw_phrase()

    @property
    def started(self) -> bool:
        """Si se ha pulsado alguna tecla. Sin ninguna no hay partida que guardar."""
        return self.tally.keystrokes > 0

    def next_phrase(self, typed: Iterable[str]) -> str:
        """Cierra la frase en curso con lo tecleado en ella y saca la siguiente."""
        self._close_phrase(typed)
        self._draw_phrase()
        return self.phrase

    def finish(self, typed: Iterable[str], seconds: float, reached_end: bool, timestamp: str) -> SessionResult:
        """Cierra la ultima frase y devuelve el resultado.

        `reached_end` solo si la partida ha llegado a su final: cortada antes se
        guarda como incompleta.
        """
        self._close_phrase(typed)
        elapsed = max(0.1, seconds)
        tally = self.tally
        return SessionResult(
            mode=self.preferences.mode,
            level=self.preferences.level,
            accents=self.preferences.accents,
            duration_seconds=elapsed,
            keystrokes=tally.keystrokes,
            correct_chars=tally.correct_chars,
            errors=tally.errors,
            accuracy=accuracy_percent(tally.keystrokes, tally.correct_chars),
            ppm=words_per_minute(tally.correct_chars, elapsed),
            completed_phrases=tally.completed_phrases,
            timestamp=timestamp,
            key_presses=dict(tally.key_presses),
            key_misses=dict(tally.key_misses),
            completed=session_is_complete(reached_end, tally.completed_phrases, self.length, timed=self.timed),
            length=self.length,
        )

    def _draw_phrase(self) -> None:
        exclude = self.done.get(self.deck, frozenset()) if self.preferences.pending else frozenset()
        self.index, self.seen[self.deck] = pick_phrase(
            self.pool, self.seen.get(self.deck, frozenset()), self.phrase, self.rng, exclude
        )
        self.phrase = self.pool[self.index]
        self.tally.start_phrase()

    def _close_phrase(self, typed: Iterable[str]) -> None:
        """Repasa las teclas de la frase. Sin llegar al final queda como saltada."""
        position = 0
        for char in typed:
            if position >= len(self.phrase):
                break
            if is_typing_char(char) and self.tally.register(self.phrase, position, char):
                position += 1
        if position < len(self.phrase):
            return
        self.tally.completed_phrases += 1
        if self.preferences.pending and self.tally.phrase_errors <= int(self.preferences.tolerance):
            self.done[self.deck], finished = mark_done(
                self.done.get(self.deck, frozenset()), self.index, len(self.pool)
            )
            self.marked += 1
            self.block_finished = self.block_finished or finished
