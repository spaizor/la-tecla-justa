"""Historial local de partidas en JSON.

La lectura es defensiva porque el fichero se puede editar a mano y no merece la
pena tumbar el arranque del juego por un historial estropeado: en ese caso se
empieza de cero.

Pero empezar de cero **no puede significar perder lo que habia**: el historial
es el unico dato que guarda el juego, y la primera partida que se termine lo
reescribe entero. Por eso un fichero ilegible se aparta como `.bak` en vez de
quedarse ahi esperando a que lo pisen (`quarantine_file`), y el guardado es
atomico (`save_history`), para que un corte a mitad de escritura no sea lo que
lo estropee.
"""

from __future__ import annotations

from pathlib import Path

from core.ajustes import DURATIONS, MODES, PHRASE_COUNTS
from core.ficheros import read_json, write_json_atomic
from core.metricas import SessionResult

# El fichero guarda mucho mas de lo que cabe en la tabla: la ventana de
# progresion necesita historia para que la linea signifique algo. Con el
# recuento por tecla cada registro ronda el kilobyte, asi que 200 partidas
# son unos 200 KB.
HISTORY_LIMIT = 200
# Filas que se pintan en la tabla del panel derecho.
HISTORY_VIEW_LIMIT = 20


class UnreadableHistory(Exception):
    """El fichero del historial existe pero no se puede interpretar.

    La levanta `read_history` para que la interfaz decida que hacer: apartar el
    fichero, avisar en pantalla y dejarlo en el log. Aqui no se hace ninguna de
    las tres cosas porque `core` no habla con el usuario ni escribe en `info.log`.
    """


def read_history(path: Path) -> list[dict]:
    """Lee las partidas guardadas y descarta lo que no sea un registro.

    Un fichero que no existe es un historial vacio, que es lo normal la primera
    vez. Uno que existe y no se puede leer es otra cosa muy distinta y no se
    puede confundir con lo anterior: son hasta `HISTORY_LIMIT` partidas que la
    proxima que se termine borraria para siempre.
    """
    if not path.exists():
        return []
    try:
        data = read_json(path)
    except (OSError, ValueError) as exc:
        # `ValueError` y no solo `JSONDecodeError`: un fichero con bytes que no
        # son UTF-8 falla antes, al decodificar, y tumbaba el arranque.
        raise UnreadableHistory(str(exc)) from exc
    if not isinstance(data, list):
        raise UnreadableHistory("el fichero no contiene una lista de partidas")
    return [item for item in data if isinstance(item, dict)]


def load_history(path: Path) -> list[dict]:
    """Lectura defensiva: un historial ilegible devuelve la lista vacia.

    Es la version que no tumba el arranque. Quien quiera enterarse de que el
    fichero estaba roto tiene que usar `read_history`.
    """
    try:
        return read_history(path)
    except UnreadableHistory:
        return []


def save_history(path: Path, records: list[dict]) -> None:
    """Guarda de forma atomica las partidas que deja `trim_history`.

    Un corte a mitad de escritura deja el historial anterior intacto en vez de
    un JSON a medias: ver `write_json_atomic`.
    """
    write_json_atomic(path, trim_history(records))


def is_complete(record: dict) -> bool:
    """Indica si la partida llego al final y cuenta para records y medias.

    Las guardadas antes de que existiera el campo se dan por completas.
    """
    return record.get("completed") is not False


def complete_records(records: list[dict]) -> list[dict]:
    """Partidas que cuentan para records y medias, en el mismo orden."""
    return [item for item in records if is_complete(item)]


def record_length(record: dict) -> int | None:
    """Longitud elegida para la partida: frases, o segundos en contrarreloj.

    Los records se comparan entre partidas de la misma longitud, porque en las
    cortas es mucho mas facil sacar un ritmo alto. Las guardadas antes de que
    existiera el campo se deducen: en contrarreloj, de lo que duraron; en
    frases, de las que se escribieron, subiendo a la opcion siguiente si se
    salto alguna (cuatro escritas son de una partida de cinco). `None` si no
    hay de donde sacarla.
    """
    length = record.get("length")
    if isinstance(length, int) and not isinstance(length, bool) and length > 0:
        return length
    try:
        if record.get("mode") == MODES[1]:
            seconds = float(record["duration_seconds"])
            # Una partida agotada se pasa de su limite unas decimas, no mas.
            return next((int(item) for item in DURATIONS if int(item) <= seconds <= int(item) + 2), None)
        phrases = int(record["completed_phrases"])
    except (KeyError, TypeError, ValueError):
        return None
    if phrases <= 0:
        return None
    return next((int(item) for item in PHRASE_COUNTS if phrases <= int(item)), None)


def trim_history(records: list[dict], limit: int = HISTORY_LIMIT) -> list[dict]:
    """Recorta a las ultimas `limit` partidas sin perder ningun record.

    La mejor partida de cada modo, nivel, variante de tildes y longitud se
    conserva por antigua que sea: si se cayera por abajo, una marca peor se
    anunciaria como record. Las que se van son las mas antiguas de las demas, y
    el orden no cambia. Los grupos son unos cincuenta como mucho, asi que
    siempre sobra sitio.
    """
    if len(records) <= limit:
        return list(records)

    best: dict[tuple[str, str, bool, int | None], int] = {}
    for index, item in enumerate(records):
        if not is_complete(item):
            continue
        key = (
            str(item.get("mode", "")),
            str(item.get("level", "")),
            item.get("accents") is True,
            record_length(item),
        )
        if key not in best or history_ppm(item) > history_ppm(records[best[key]]):
            best[key] = index

    # Los records primero y despues las mas recientes, que son las primeras de
    # la lista, hasta llenar el cupo.
    keep = set(sorted(best.values())[:limit])
    for index in range(len(records)):
        if len(keep) >= limit:
            break
        keep.add(index)
    return [item for index, item in enumerate(records) if index in keep]


def history_ppm(record: dict) -> float:
    """Lee el ppm de un registro del historial sin romperse con datos raros."""
    try:
        return float(record.get("ppm_value", 0.0))
    except (TypeError, ValueError):
        return 0.0


def mode_label(record: dict) -> str:
    """Modo de la partida con la inicial de la dificultad: `Frases (F)`.

    La dificultad no tiene columna propia en la tabla: cabe en la del modo y
    ahorra un hueco del ancho de la palabra `Contrarreloj`. Las partidas
    guardadas antes de que se registrara el nivel se quedan con el modo a secas.
    """
    mode = str(record.get("mode", "-")) or "-"
    level = str(record.get("level", "")).strip()
    if not level or mode == "-":
        return mode
    return f"{mode} ({level[0].upper()})"


def duration_label(record: dict) -> str:
    """Duracion de la partida como `m:ss`.

    El JSON guarda los segundos con un decimal, que en una columna estrecha se
    lee peor que el reloj: en contrarreloj `60.1` es el minuto de siempre y en
    frases lo que interesa es el orden de magnitud, no la decima.
    """
    try:
        seconds = int(float(record.get("duration_seconds", 0.0)))
    except (TypeError, ValueError):
        return "-"
    if seconds < 0:
        return "-"
    return f"{seconds // 60}:{seconds % 60:02d}"


def record_from_result(result: SessionResult) -> dict:
    """Convierte una sesion terminada en el registro que se guarda.

    El ppm va dos veces: `ppm` ya formateado para la tabla y `ppm_value` con el
    numero, que es del que sale el mejor ritmo.

    El recuento por tecla va en dos diccionarios planos, no en uno de pares:
    con la sangria del JSON cada lista ocuparia cuatro lineas por tecla.
    `key_presses` lleva todas las teclas, tambien las que no se fallaron,
    porque sin ellas la tasa de fallo de varias partidas juntas saldria
    inflada.
    """
    return {
        "timestamp": result.timestamp,
        "mode": result.mode,
        "level": result.level,
        "accents": result.accents,
        "duration_seconds": round(result.duration_seconds, 1),
        "keystrokes": result.keystrokes,
        "correct_chars": result.correct_chars,
        "errors": result.errors,
        "accuracy": f"{result.accuracy:.1f}%",
        "ppm": f"{result.ppm:.1f}",
        "ppm_value": round(result.ppm, 3),
        "completed_phrases": result.completed_phrases,
        "length": result.length,
        "completed": result.completed,
        "key_presses": dict(sorted(result.key_presses.items())),
        "key_misses": dict(sorted(result.key_misses.items())),
    }
