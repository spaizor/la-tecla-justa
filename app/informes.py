"""Lo que ensenan el historial, la progresion y el README, listo para la pagina.

Aqui no se calcula nada nuevo: las cuentas son las de `core/estadisticas.py` y el
formato, el de `utils/markdown.py`. Solo se juntan en diccionarios que puedan ir
en JSON.
"""

from __future__ import annotations

from dataclasses import asdict

from core.ajustes import MODES, Goal
from core.estadisticas import (
    GOAL_WINDOW,
    SMOOTH_WINDOW,
    WEAK_KEY_MIN_PRESSES,
    accuracy_series,
    filter_records,
    goal_hits,
    has_key_data,
    key_totals,
    meets_goal,
    moving_average,
    ppm_series,
    record_accents,
    record_accuracy,
    record_level,
    record_mode,
    stats_by_mode,
    summarize,
    trend,
    weak_keys,
)
from core.frases import PHRASE_LEVELS, level_label, phrase_variant, phrases_for
from core.historial import (
    HISTORY_LIMIT,
    complete_records,
    duration_label,
    history_ppm,
    is_complete,
    record_length,
)
from core.sorteo import deck_key, done_count
from utils.markdown import Heading, heading_anchor, parse_markdown


def game_name(record: dict) -> str:
    """Modo y nivel de una partida: `Frases · Fácil`."""
    level = record_level(record)
    return record_mode(record) if level == "-" else f"{record_mode(record)} · {level_label(level)}"


def game_length(record: dict) -> str:
    """Longitud elegida, `3 frases` o `60 s`. Vacia si no se sabe."""
    length = record_length(record)
    if length is None:
        return ""
    if record_mode(record) == MODES[1]:
        return f"{length} s"
    return "1 frase" if length == 1 else f"{length} frases"


def history_report(records: list[dict], goal: Goal | None) -> dict:
    """Las partidas guardadas, de la ultima a la primera, y la mejor de todas.

    El objetivo es el de ahora, no el que hubiera al jugar cada partida: el
    registro no lo guarda, y la progresion cuenta igual.
    """
    best = max(complete_records(records), key=history_ppm, default=None)
    return {
        "limit": HISTORY_LIMIT,
        "best": None if best is None else {"ppm": history_ppm(best), "name": game_name(best), "date": _date(best)},
        "games": [
            {
                "date": _date(item),
                "name": game_name(item),
                "length": game_length(item),
                "accents": record_accents(item),
                "ppm": history_ppm(item),
                "accuracy": record_accuracy(item),
                "errors": item.get("errors", 0),
                # Las partidas de antes de que existiera el campo no lo traen: un
                # 0 se leeria como que no se completo ninguna.
                "phrases": item.get("completed_phrases"),
                "time": duration_label(item),
                "completed": is_complete(item),
                "goal": goal is not None and is_complete(item) and meets_goal(item, goal.ppm, goal.accuracy),
            }
            for item in records
        ],
    }


def progress_report(
    records: list[dict],
    goal: Goal | None,
    done: dict[str, frozenset[int]],
    mode: str = "",
    level: str = "",
    accents: bool | None = None,
) -> dict:
    """La evolucion de las partidas completas que pasan el filtro.

    Las cortadas a medias se quedan fuera: falsearian las medias y la linea. Las
    series van de la mas antigua a la mas reciente.
    """
    complete = complete_records(records)
    chosen = filter_records(complete, mode, level, accents)
    stats = summarize(chosen)
    groups = stats_by_mode(chosen, game_name)
    # Con un solo grupo, el total seria la misma fila dos veces.
    if len(groups) > 1:
        groups.append(summarize(chosen, "Total"))
    with_keys = [item for item in chosen if has_key_data(item)]
    return {
        "total": len(complete),
        "stats": asdict(stats),
        "games": [{"date": _date(item), "name": game_name(item)} for item in reversed(chosen)],
        "ppm": _series(ppm_series(chosen)),
        "accuracy": _series(accuracy_series(chosen)),
        "window": SMOOTH_WINDOW,
        "goal": None if goal is None else _goal_progress(chosen, goal),
        "groups": [asdict(group) for group in groups],
        "keys": {
            "games": len(with_keys),
            "min_presses": WEAK_KEY_MIN_PRESSES,
            "items": [{**asdict(item), "rate": item.miss_rate} for item in weak_keys(key_totals(with_keys))],
        },
        "blocks": _blocks(done),
    }


def readme_report(source: str) -> list[dict]:
    """Los bloques del README, cada uno con su tipo y los titulos con su ancla."""
    blocks = []
    for block in parse_markdown(source):
        data = {"type": type(block).__name__.lower(), **asdict(block)}
        if isinstance(block, Heading):
            data["anchor"] = heading_anchor(block.text)
        blocks.append(data)
    return blocks


def _date(record: dict) -> str:
    return str(record.get("timestamp", "-"))


def _series(values: list[float]) -> dict:
    """Una metrica: cada partida, su media movil y la tendencia.

    `trend` es `None` mientras no haya dos tramos enteros que comparar: la cuenta
    daria cero, que no es lo mismo que seguir igual.
    """
    enough = len(values) >= SMOOTH_WINDOW * 2
    return {"values": values, "smooth": moving_average(values), "trend": trend(values) if enough else None}


def _goal_progress(records: list[dict], goal: Goal) -> dict:
    hits, looked = goal_hits(records, goal.ppm, goal.accuracy)
    return {"ppm": goal.ppm, "accuracy": goal.accuracy, "hits": hits, "looked": looked, "window": GOAL_WINDOW}


def _blocks(done: dict[str, frozenset[int]]) -> list[dict]:
    """Frases completadas de cada bloque. No siguen el filtro: no salen del historial."""
    blocks = []
    for accents in (False, True):
        for level in PHRASE_LEVELS:
            total = len(phrases_for(level, accents))
            count = done_count(done.get(deck_key(level, phrase_variant(accents)), frozenset()), total)
            blocks.append(
                {"name": f"{level_label(level)} {'con' if accents else 'sin'} tildes", "done": count, "total": total}
            )
    return blocks
