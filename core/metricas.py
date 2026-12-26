"""Recuento de pulsaciones y metricas derivadas de una sesion.

Aqui no hay nada de Tkinter a proposito: la mecanica del juego se puede probar
sin abrir la ventana, que es lo que hacen los tests.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

# Convencion estandar: 5 pulsaciones = 1 palabra. No lo cambies sin motivo, es
# lo que hace comparables los resultados con los de cualquier otra prueba.
WORDS_PER_UNIT = 5


def key_for(char: str) -> str:
    """Tecla a la que se apunta un caracter de la frase.

    Mayusculas y minusculas son la misma tecla fisica, y fallar la `A` suele
    ser fallar el Shift, asi que se juntan. Las vocales con tilde no: `lower`
    no se las quita, y van aparte a proposito, porque en ellas el fallo esta
    en la tecla muerta y no en la letra.
    """
    return char.lower()


def is_typing_char(char: str) -> bool:
    """Indica si el caracter de un evento de teclado cuenta como pulsacion.

    Se filtra por el caracter y no por las teclas modificadoras a proposito: en
    Windows AltGr llega con Control y Alt marcados, asi que mirar el estado
    dejaria fuera la arroba, la barra invertida y las llaves. Los atajos reales
    (Ctrl+V, Ctrl+A) traen caracteres de control, que no son imprimibles, y las
    teclas sin caracter (flechas, F5, retroceso) traen cadena vacia.

    Una tecla muerta seguida de una letra que no la admite manda los dos
    caracteres en el mismo evento (`´x`). Es texto que no toca, asi que cuenta:
    nunca coincide con el caracter pendiente y se apunta como un fallo.
    """
    return bool(char) and char.isprintable()


def resolve_keystroke(target: str, position: int, char: str) -> bool:
    """Indica si la pulsacion acierta el caracter pendiente de la frase."""
    return position < len(target) and char == target[position]


@dataclass
class SessionTally:
    """Recuento de una sesion. Solo crece: un error cometido no se deshace.

    Como la tecla equivocada no avanza el cursor, lo tecleado es siempre un
    prefijo correcto de la frase y basta con dos contadores: las pulsaciones y
    los fallos. Los caracteres acertados son la diferencia entre ambos.

    Los mismos dos contadores se llevan ademas por tecla, apuntados al
    caracter que tocaba y no al que se pulso: `key_presses` son las
    pulsaciones dirigidas a esa tecla y `key_misses` las que fallaron. Con los
    dos sale la tasa de fallo de cada tecla; con solo los fallos, las teclas
    flojas serian siempre la `e`, la `a` y el espacio, que son las que mas salen.
    """

    keystrokes: int = 0
    errors: int = 0
    completed_phrases: int = 0
    # Fallos de la frase en curso. Con cero al terminarla, la frase cuenta como
    # escrita sin errores (casilla «Solo frases pendientes»).
    phrase_errors: int = 0
    last_wrong: str = field(default="", repr=False)
    key_presses: Counter[str] = field(default_factory=Counter, repr=False)
    key_misses: Counter[str] = field(default_factory=Counter, repr=False)

    @property
    def correct_chars(self) -> int:
        """Caracteres entregados correctamente en toda la sesion."""
        return self.keystrokes - self.errors

    def start_phrase(self) -> None:
        """Olvida la ultima tecla fallada y los fallos de la frase anterior."""
        self.last_wrong = ""
        self.phrase_errors = 0

    def register(self, target: str, position: int, char: str) -> bool:
        """Apunta la pulsacion y devuelve si acerto el caracter pendiente.

        Una tecla equivocada repetida seguida solo cuenta una vez: dejarla
        apoyada dispararia errores a la velocidad de la autorrepeticion del
        teclado. Un fallo distinto por medio si vuelve a contar. El recuento
        por tecla sigue la misma regla, asi que su suma coincide con los
        contadores de la sesion.
        """
        expected = key_for(target[position]) if position < len(target) else ""

        if resolve_keystroke(target, position, char):
            self.keystrokes += 1
            self.last_wrong = ""
            self._count_key(expected, missed=False)
            return True

        if char != self.last_wrong:
            self.keystrokes += 1
            self.errors += 1
            self.phrase_errors += 1
            self.last_wrong = char
            self._count_key(expected, missed=True)
        return False

    def _count_key(self, key: str, missed: bool) -> None:
        # Sin caracter pendiente (mas alla del final) no hay tecla a la que
        # apuntarlo. La mecanica no llega ahi, pero `register` lo admite.
        if not key:
            return
        self.key_presses[key] += 1
        if missed:
            self.key_misses[key] += 1


@dataclass
class SessionResult:
    """Resumen de una sesion finalizada."""

    mode: str
    level: str
    accents: bool
    duration_seconds: float
    keystrokes: int
    correct_chars: int
    errors: int
    accuracy: float
    ppm: float
    completed_phrases: int
    timestamp: str
    key_presses: dict[str, int] = field(default_factory=dict)
    key_misses: dict[str, int] = field(default_factory=dict)
    # `False` si la partida se corto antes de acabar: se guarda, pero no
    # cuenta para records ni medias (ver `session_is_complete`).
    completed: bool = True
    # Frases elegidas, o segundos en contrarreloj. Los records van por longitud.
    length: int | None = None


def session_is_complete(reached_end: bool, completed_phrases: int, phrase_target: int, timed: bool) -> bool:
    """Indica si la partida cuenta para records y medias.

    Una partida cortada no cuenta: dos letras rapidas y Escape daban 240 ppm, y
    eso se quedaba como record. Llegar al final tampoco basta en el modo frases,
    porque saltandolas con Tab se llega igual: hace falta haber escrito al menos
    la mitad de las elegidas. Con menos, una partida de diez en la que solo se
    escribe la primera competiria con las de diez de verdad. El contrarreloj ya mide siempre el tiempo completo.
    """
    return reached_end and (timed or (completed_phrases > 0 and completed_phrases * 2 >= phrase_target))


def accuracy_percent(keystrokes: int, correct_chars: int) -> float:
    """Porcentaje de pulsaciones acertadas al primer intento."""
    if keystrokes <= 0:
        return 100.0
    return correct_chars / keystrokes * 100.0


def words_per_minute(correct_chars: int, elapsed_seconds: float) -> float:
    """Convierte las pulsaciones correctas en palabras por minuto."""
    if elapsed_seconds <= 0 or correct_chars <= 0:
        return 0.0
    return (correct_chars / WORDS_PER_UNIT) / (elapsed_seconds / 60.0)
