"""Analisis del historial: medias, mejores marcas y evolucion del ritmo.

Vive en `core/` por lo mismo que `metricas.py`: no importa Tkinter y se puede
probar sin abrir ventana. La ventana de progresion solo pinta lo que sale de
aqui.

Todo lee de los registros del JSON, que se pueden editar a mano y arrastran
partidas viejas con campos que ya no existen, asi que las lecturas son
defensivas: un registro raro no cuenta, pero no tumba el analisis.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from core.frases import PHRASE_LEVELS, level_key
from core.historial import history_ppm, is_complete, mode_label, record_length
from core.metricas import key_for

# Partidas minimas para que la media movil tenga sentido. Con menos, la linea
# suavizada seria la misma que la cruda y solo estorbaria.
SMOOTH_WINDOW = 5
# Pulsaciones minimas de una tecla para entrar entre las flojas: con menos, una
# `@` fallada en la unica vez que salio encabezaria la lista con un 100%.
WEAK_KEY_MIN_PRESSES = 10
WEAK_KEY_LIMIT = 8
# Partidas recientes sobre las que se cuenta si se cumple el objetivo.
GOAL_WINDOW = 10


def record_accuracy(record: dict) -> float:
    """Precision de un registro como numero.

    El JSON la guarda ya formateada (`"86.8%"`) porque es lo que pinta la
    tabla, asi que para analizarla hay que quitarle el simbolo.
    """
    raw = record.get("accuracy", 0.0)
    if isinstance(raw, (int, float)):
        return float(raw)
    try:
        return float(str(raw).strip().rstrip("%"))
    except (TypeError, ValueError):
        return 0.0


def record_level(record: dict) -> str:
    """Clave de la dificultad de la partida, o `-` si el registro no la trae.

    Pasa por `level_key` porque hay registros antiguos con el nombre escrito con
    tilde, y si no saldrian como otro nivel.
    """
    level = level_key(str(record.get("level", "")).strip())
    return level or "-"


def record_mode(record: dict) -> str:
    """Modo de la partida, o `-` si el registro no lo trae."""
    mode = str(record.get("mode", "")).strip()
    return mode or "-"


def record_accents(record: dict) -> bool | None:
    """Si la partida fue con tildes, o `None` si el registro no lo dice."""
    accents = record.get("accents")
    return accents if isinstance(accents, bool) else None


def filter_records(
    records: list[dict],
    mode: str = "",
    level: str = "",
    accents: bool | None = None,
) -> list[dict]:
    """Deja las partidas de un modo, una dificultad y una variante de tildes.

    Cadena vacia o `None` son todas.

    El filtro existe porque el ppm de `Facil` sin tildes y el de `Dificil` con
    ellas no son la misma medida: mezclarlos en una linea da una evolucion que
    solo cuenta a que nivel jugaste ese dia.
    """
    result = records
    if mode:
        result = [item for item in result if record_mode(item) == mode]
    if level:
        result = [item for item in result if record_level(item) == level]
    if accents is not None:
        result = [item for item in result if record_accents(item) is accents]
    return list(result)


def available_modes(records: list[dict]) -> list[str]:
    """Modos presentes en el historial, en orden alfabetico."""
    return sorted({record_mode(item) for item in records if record_mode(item) != "-"})


def available_levels(records: list[dict]) -> list[str]:
    """Dificultades presentes en el historial, de la mas facil a la mas dificil.

    El orden no es alfabetico: `Dificil, Facil, Normal` no dice nada. Los
    niveles que no reconoce van detras, por si el JSON trae algo a mano.
    """
    order = {level: index for index, level in enumerate(PHRASE_LEVELS)}
    levels = {record_level(item) for item in records if record_level(item) != "-"}
    return sorted(levels, key=lambda level: (order.get(level, 99), level))


@dataclass(frozen=True)
class GroupStats:
    """Resumen de un conjunto de partidas."""

    label: str
    games: int
    ppm_avg: float
    ppm_best: float
    accuracy_avg: float
    errors_total: int
    # Variante de tildes del grupo. `None` en los que mezclan o no lo saben.
    accents: bool | None = None


def summarize(records: list[dict], label: str = "Total", accents: bool | None = None) -> GroupStats:
    """Medias y mejor marca de un grupo de partidas."""
    if not records:
        return GroupStats(label, 0, 0.0, 0.0, 0.0, 0, accents)

    ppms = [history_ppm(item) for item in records]
    accuracies = [record_accuracy(item) for item in records]
    errors = 0
    for item in records:
        try:
            errors += int(item.get("errors", 0))
        except (TypeError, ValueError):
            continue

    return GroupStats(
        label=label,
        games=len(records),
        ppm_avg=sum(ppms) / len(ppms),
        ppm_best=max(ppms),
        accuracy_avg=sum(accuracies) / len(accuracies),
        errors_total=errors,
        accents=accents,
    )


def stats_by_mode(records: list[dict]) -> list[GroupStats]:
    """Desglose por modo, dificultad y tildes, con la etiqueta de la tabla.

    Reutiliza `mode_label` para que el desglose se lea igual que la columna
    MODO del panel principal: `Frases (N)`. Las tildes van aparte, en `accents`:
    las teclas muertas bajan tanto el ritmo que una media de las dos variantes
    no diria nada. Primero va la variante sin tildes.
    """
    groups: dict[tuple[str, bool | None], list[dict]] = {}
    for item in records:
        groups.setdefault((mode_label(item), record_accents(item)), []).append(item)
    ordered = sorted(groups.items(), key=lambda pair: (pair[0][0], pair[0][1] is None, pair[0][1] is True))
    return [summarize(group, label, accents) for (label, accents), group in ordered]


def ppm_series(records: list[dict]) -> list[float]:
    """Ppm de cada partida de la mas antigua a la mas reciente.

    El historial se guarda al reves, con la ultima partida arriba, que es como
    lo quiere la tabla. Una grafica de progresion lo quiere al derecho.
    """
    return [history_ppm(item) for item in reversed(records)]


def accuracy_series(records: list[dict]) -> list[float]:
    """Precision de cada partida, en el mismo orden que `ppm_series`."""
    return [record_accuracy(item) for item in reversed(records)]


def moving_average(values: list[float], window: int = SMOOTH_WINDOW) -> list[float]:
    """Media movil de la serie, del mismo largo que la entrada.

    Los primeros puntos promedian lo que hay hasta ellos en vez de quedarse sin
    valor: asi la linea suavizada arranca a la vez que la cruda y no hay que
    cuadrar dos ejes distintos.
    """
    if window < 1 or not values:
        return list(values)

    result = []
    for index in range(len(values)):
        chunk = values[max(0, index - window + 1) : index + 1]
        result.append(sum(chunk) / len(chunk))
    return result


def trend(values: list[float], window: int = SMOOTH_WINDOW) -> float:
    """Diferencia entre las ultimas `window` partidas y las `window` anteriores.

    Es la respuesta a «estoy mejorando?» sin ajustar una recta: positivo si el
    ultimo tramo va mejor que el de antes. Con menos de dos tramos completos no
    hay nada que comparar y devuelve cero.
    """
    if len(values) < window * 2 or window < 1:
        return 0.0

    recent = values[-window:]
    previous = values[-window * 2 : -window]
    return sum(recent) / len(recent) - sum(previous) / len(previous)


def previous_best(records: list[dict], mode: str, level: str, accents: bool, length: int) -> float | None:
    """Mejor ppm guardado en el mismo modo, nivel, variante de tildes y longitud.

    Es contra lo que se mide si una partida recien jugada es un record, asi que
    se llama antes de guardarla. Las tildes cuentan: las teclas muertas bajan
    mucho el ritmo, y un record sin tildes no se bate escribiendo con ellas. La longitud
    tambien (`record_length`): una frase suelta no compite con diez. `None` si no hay
    partidas del grupo, que en la primera no hay nada que batir. Las partidas
    cortadas antes de acabar no cuentan.
    """
    group = [
        item
        for item in filter_records(records, mode, level, accents)
        if is_complete(item) and record_length(item) == length
    ]
    if not group:
        return None
    return max(history_ppm(item) for item in group)


def goal_hits(records: list[dict], ppm_goal: float, accuracy_goal: float, window: int = GOAL_WINDOW) -> tuple[int, int]:
    """Partidas recientes que cumplen el objetivo, y cuantas se han mirado.

    Cumplir es llegar a las dos cifras **en la misma partida**: 70 ppm al 85%
    no cumple un objetivo de 60 ppm al 97%, por mucho ritmo que lleve. Los
    registros llegan con la ultima partida arriba, asi que las recientes son
    las primeras.
    """
    recent = records[:window]
    hits = sum(1 for item in recent if meets_goal(item, ppm_goal, accuracy_goal))
    return hits, len(recent)


def meets_goal(record: dict, ppm_goal: float, accuracy_goal: float) -> bool:
    """Indica si una partida llega a las dos cifras del objetivo a la vez.

    Mira el registro y no la `SessionResult` para que el aviso al terminar la
    partida y el recuento de la ventana de progresion no discrepen en el
    limite: el registro guarda la precision redondeada a un decimal.
    """
    return history_ppm(record) >= ppm_goal and record_accuracy(record) >= accuracy_goal


@dataclass(frozen=True)
class KeyStats:
    """Pulsaciones dirigidas a una tecla y cuantas de ellas fallaron."""

    key: str
    presses: int
    misses: int

    @property
    def miss_rate(self) -> float:
        """Porcentaje de pulsaciones falladas en esta tecla."""
        if self.presses <= 0:
            return 0.0
        return self.misses / self.presses * 100.0


def key_label(key: str) -> str:
    """Nombre de la tecla para mostrarla: el espacio no se ve escrito tal cual."""
    return "espacio" if key == " " else key


def _key_counts(raw: object) -> dict[str, int]:
    """Lee uno de los dos recuentos por tecla de un registro, sin romperse."""
    if not isinstance(raw, dict):
        return {}
    result: dict[str, int] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or len(key) != 1:
            continue
        try:
            count = int(value)
        except (TypeError, ValueError):
            continue
        if count > 0:
            # Se vuelve a pasar por `key_for` por si el JSON se ha editado a
            # mano con una mayuscula: si no, saldria como otra tecla.
            normalized = key_for(key)
            result[normalized] = result.get(normalized, 0) + count
    return result


def has_key_data(record: dict) -> bool:
    """Indica si la partida guarda recuento por tecla.

    Las anteriores a que se registrara no lo tienen, y no es lo mismo que una
    partida sin fallos: esa si lo trae, con todas las teclas a cero fallos.
    """
    return isinstance(record.get("key_presses"), dict)


def key_totals(records: list[dict]) -> list[KeyStats]:
    """Suma por tecla las pulsaciones y los fallos de varias partidas.

    Un fallo de una tecla sin pulsaciones, o mas fallos que pulsaciones, solo
    puede venir de un JSON tocado a mano: se recorta para que la tasa no pase
    del 100%.
    """
    presses: Counter[str] = Counter()
    misses: Counter[str] = Counter()
    for item in records:
        item_presses = _key_counts(item.get("key_presses"))
        item_misses = _key_counts(item.get("key_misses"))
        for key, count in item_presses.items():
            presses[key] += count
            misses[key] += min(item_misses.get(key, 0), count)
    return [KeyStats(key, presses[key], misses[key]) for key in sorted(presses)]


def weak_keys(
    stats: list[KeyStats],
    min_presses: int = WEAK_KEY_MIN_PRESSES,
    limit: int = WEAK_KEY_LIMIT,
) -> list[KeyStats]:
    """Teclas con mas tasa de fallo, para mirar muchas partidas juntas.

    Se ordena por tasa y no por fallos: por fallos ganarian siempre las teclas
    que mas salen. Por eso hace falta el minimo de pulsaciones.
    """
    candidates = [item for item in stats if item.misses > 0 and item.presses >= min_presses]
    candidates.sort(key=lambda item: (-item.miss_rate, -item.misses, item.key))
    return candidates[:limit]


def most_missed(stats: list[KeyStats], limit: int = 3) -> list[KeyStats]:
    """Teclas mas falladas, para el resumen de una sola partida.

    En una partida hay muy pocas pulsaciones por tecla para que la tasa diga
    nada, y lo que uno recuerda al terminar es donde se ha trabado mas veces.
    """
    candidates = [item for item in stats if item.misses > 0]
    candidates.sort(key=lambda item: (-item.misses, -item.miss_rate, item.key))
    return candidates[:limit]
