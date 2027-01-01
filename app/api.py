"""Lo que la pagina le puede pedir al juego.

pywebview ensena a JavaScript todo lo que no empiece por guion bajo, y llama a
cada metodo desde un hilo propio: por eso lo interno va con guion bajo y lo que
toca los datos pasa por `_lock`. Todo lo que se devuelve tiene que poder ir en JSON.

Las claves de lo elegido (`modo`, `nivel`, `frases`...) son las de `ajustes.json`,
asi que lo que llega de la pagina se comprueba con la misma lectura defensiva.
"""

from __future__ import annotations

import time
import webbrowser
from pathlib import Path
from threading import RLock

from app.informes import game_name, history_report, progress_report, readme_report
from core.ajustes import (
    DURATIONS,
    GOAL_ACCURACY_RANGE,
    GOAL_PPM_RANGE,
    MODES,
    PHRASE_COUNTS,
    PREFERENCES_KEY,
    STYLES,
    TOLERANCES,
    Goal,
    UnreadableSettings,
    goal_from_settings,
    load_settings,
    preferences_from_settings,
    read_settings,
    save_settings,
    settings_to_update,
    style_from_settings,
    valid_goal,
    with_goal,
    with_preferences,
    with_style,
)
from core.estadisticas import key_totals, meets_goal, most_missed, previous_best, record_accuracy
from core.ficheros import quarantine_file
from core.frases import PHRASE_LEVELS, level_label, phrase_variant, phrases_for
from core.historial import (
    UnreadableHistory,
    history_ppm,
    read_history,
    record_from_result,
    save_history,
    trim_history,
)
from core.metricas import SessionResult
from core.partida import GameSession
from core.sorteo import deck_key, done_count, done_from_settings, seen_from_settings, with_done, with_seen
from utils.logger_config import log_event, log_exception, log_warning
from utils.paths import HISTORY_PATH, SETTINGS_PATH, can_write
from utils.readme import link_url, read_readme
from utils.version import APP_VERSION
from utils.windows import caps_lock_on


class GameApi:
    """Puente entre la pagina y `core/`. Tiene el historial y los ajustes en memoria."""

    def __init__(self, history_path: Path = HISTORY_PATH, settings_path: Path = SETTINGS_PATH) -> None:
        self._lock = RLock()
        self._history_path = history_path
        self._settings_path = settings_path
        self._session: GameSession | None = None
        self._warnings: list[str] = []
        self._records = self._load_history()
        # Con los ajustes ilegibles y sin poder apartarlos no se guarda nada en
        # ellos: seria escribir un juego de cero encima de lo que tengan.
        self._settings_blocked = False
        settings = self._load_settings()
        self._seen = seen_from_settings(settings)
        self._done = done_from_settings(settings)
        self._preferences = preferences_from_settings(settings)
        self._style = style_from_settings(settings)
        # Lo ultimo que se sabe guardado, para no escribir al cerrar si no cambia.
        self._saved_preferences = self._preferences
        if not can_write(history_path.parent):
            self._warnings.append(
                f"No se puede escribir en la carpeta del juego:\n{history_path.parent}\n\n"
                "Puedes jugar, pero no se guardarán las partidas ni los ajustes. "
                "Muévelo a una carpeta tuya, como Documentos."
            )

    def load(self) -> dict:
        """Lo que necesita la pagina para pintarse al abrir."""
        with self._lock:
            warnings, self._warnings = self._warnings, []
            return {
                "version": APP_VERSION,
                "modes": MODES,
                "counts": PHRASE_COUNTS,
                "durations": DURATIONS,
                "tolerances": TOLERANCES,
                "levels": [{"key": level, "label": level_label(level)} for level in PHRASE_LEVELS],
                "styles": [{"key": key, "label": label} for key, label in STYLES.items()],
                "choice": with_preferences({}, self._preferences)[PREFERENCES_KEY],
                "overview": self._overview(),
                "warnings": warnings,
            }

    def choose(self, choice: dict) -> dict:
        """Apunta lo elegido y devuelve el record, el objetivo y las completadas."""
        with self._lock:
            self._preferences = preferences_from_settings({PREFERENCES_KEY: choice})
            return self._overview()

    def set_style(self, style: str) -> None:
        """Recuerda el estilo elegido. Se guarda en el momento, no al cerrar."""
        with self._lock:
            if style not in STYLES:
                return
            self._style = style
            if self._settings_blocked:
                return
            try:
                save_settings(self._settings_path, with_style(settings_to_update(self._settings_path), style))
            except OSError as exc:
                log_exception("ERROR_GUARDANDO_ESTILO", exc)

    def start(self) -> dict:
        """Empieza una partida con lo elegido y devuelve la primera frase."""
        with self._lock:
            self._session = GameSession(self._preferences, self._seen, self._done)
            return {
                "phrase": self._session.phrase,
                "timed": self._session.timed,
                "length": self._session.length,
                "done": self._done_info() if self._preferences.pending else None,
                # La pagina lo ve con cada tecla, pero antes de la primera no lo sabe.
                "caps_lock": caps_lock_on(),
                "rival": self._rival(),
                "mean_length": sum(map(len, self._session.pool)) / len(self._session.pool),
            }

    def next_phrase(self, typed: list[str]) -> dict:
        """Cierra la frase en curso con las teclas pulsadas en ella y da la siguiente."""
        with self._lock:
            marked = self._session.marked
            phrase = self._session.next_phrase(typed)
            return {
                "phrase": phrase,
                "done": self._done_info() if self._preferences.pending else None,
                # Si la que se acaba de cerrar ha quedado completada, para avisarlo.
                "marked": self._session.marked > marked,
            }

    def finish(self, typed: list[str], seconds: float, reached_end: bool) -> dict | None:
        """Termina la partida y la guarda. `None` si no se llego a escribir nada."""
        with self._lock:
            session, self._session = self._session, None
            if session is None:
                return None
            result = session.finish(typed, seconds, reached_end, time.strftime("%d-%m-%Y %H:%M"))
            # Tambien si se cancela: las frases que se han visto ya cuentan como salidas.
            self._save_phrases()
            if not session.started:
                return None

            # La mejor marca se busca antes de guardar: despues, la partida nueva
            # estaria en la lista y se compararia consigo misma.
            best = previous_best(self._records, result.mode, result.level, result.accents, result.length)
            record = record_from_result(result)
            warning = self._save_record(record)
            self._log_result(result)
            block = ""
            if session.block_finished:
                block = f"{level_label(result.level)} {'con tildes' if result.accents else 'sin tildes'}"
                log_event("BLOQUE_COMPLETADO", nivel=result.level, tildes="si" if result.accents else "no")
            return {
                "ppm": result.ppm,
                "accuracy": result.accuracy,
                "errors": result.errors,
                "keystrokes": result.keystrokes,
                "phrases": result.completed_phrases,
                "seconds": result.duration_seconds,
                "completed": result.completed,
                "best": best,
                "is_record": result.completed and best is not None and result.ppm > best,
                "goal": self._goal_info(record) if result.completed else None,
                "missed": [
                    {"key": item.key, "misses": item.misses, "presses": item.presses}
                    for item in most_missed(key_totals([record]))
                ],
                "done": self._done_info() if session.preferences.pending else None,
                "marked": session.marked,
                "block": block,
                "warning": warning,
            }

    def history(self) -> dict:
        """Las partidas guardadas, para la tabla del historial."""
        with self._lock:
            return history_report(self._records, self._goal())

    def delete_game(self, index: int, date: str) -> dict:
        """Borra una partida y devuelve `error` (vacio si ha ido bien) y el historial.

        Es el unico camino por el que el juego pierde datos a proposito. Se
        localiza por su posicion, porque dos partidas pueden coincidir en todo, y
        la fecha confirma que la tabla y la lista hablan de la misma.
        """
        with self._lock:
            error = ""
            if 0 <= index < len(self._records) and self._records[index].get("timestamp", "-") == date:
                left = self._records[:index] + self._records[index + 1 :]
                try:
                    save_history(self._history_path, left)
                except OSError as exc:
                    # El fichero sigue teniendo la partida, y la lista tambien.
                    log_exception("ERROR_BORRANDO_PARTIDA", exc)
                    error = f"No se pudo borrar la partida:\n{exc}"
                else:
                    log_event("PARTIDA_BORRADA", fecha=date, modo=game_name(self._records[index]))
                    self._records = left
            return {"error": error, "history": self.history()}

    def progress(self, mode: str = "", level: str = "", accents: bool | None = None) -> dict:
        """La evolucion de las partidas que pasan el filtro. Vacio o `None` son todas."""
        with self._lock:
            return progress_report(self._records, self._goal(), self._done, mode, level, accents)

    def set_goal(self, ppm: float | None, accuracy: float | None) -> str:
        """Fija el objetivo. Devuelve el motivo si no se ha podido, o vacio."""
        if ppm is None or accuracy is None or not valid_goal(ppm, accuracy):
            return (
                f"El objetivo tiene que ser un ritmo de {GOAL_PPM_RANGE[0]:g} a {GOAL_PPM_RANGE[1]:g} ppm "
                f"y una precisión de {GOAL_ACCURACY_RANGE[0]:g} a {GOAL_ACCURACY_RANGE[1]:g}%."
            )
        error = self._store_goal(Goal(ppm, accuracy))
        if not error:
            log_event("OBJETIVO_FIJADO", ppm=f"{ppm:g}", precision=f"{accuracy:g}%")
        return error

    def clear_goal(self) -> str:
        """Quita el objetivo. Devuelve el motivo si no se ha podido, o vacio."""
        error = self._store_goal(None)
        if not error:
            log_event("OBJETIVO_QUITADO")
        return error

    def readme(self) -> list[dict]:
        """Los bloques del README."""
        return readme_report(read_readme())

    def open_link(self, target: str) -> str:
        """Abre en el navegador un enlace del README. Devuelve el aviso si no puede."""
        url = link_url(target)
        return "" if webbrowser.open(url) else f"No se ha podido abrir el navegador. La dirección es:\n{url}"

    def log_error(self, text: str) -> None:
        """Deja en `info.log` un fallo de la pagina, que no tiene consola donde verse."""
        log_warning("ERROR_EN_PAGINA", text)

    def _save_preferences(self) -> None:
        """Guarda lo elegido si ha cambiado desde la ultima vez. Lo llama el cierre."""
        with self._lock:
            if self._settings_blocked or self._preferences == self._saved_preferences:
                return
            try:
                settings = settings_to_update(self._settings_path)
                save_settings(self._settings_path, with_preferences(settings, self._preferences))
                self._saved_preferences = self._preferences
            except OSError as exc:
                log_exception("ERROR_GUARDANDO_PREFERENCIAS", exc)

    def _save_phrases(self) -> None:
        """Guarda las frases que ya han salido, las completadas y lo elegido.

        Se llama al terminar la partida y no con cada frase, que seria escribir
        en disco mientras tecleas. Se relee el fichero antes para no pisar el
        objetivo. Si falla solo se apunta en el log.
        """
        if self._settings_blocked:
            return
        try:
            settings = with_seen(settings_to_update(self._settings_path), self._seen)
            settings = with_done(settings, self._done)
            save_settings(self._settings_path, with_preferences(settings, self._preferences))
            self._saved_preferences = self._preferences
        except OSError as exc:
            log_exception("ERROR_GUARDANDO_FRASES_VISTAS", exc)

    def _store_goal(self, goal: Goal | None) -> str:
        """Guarda o quita el objetivo sin tocar el resto de los ajustes."""
        with self._lock:
            try:
                save_settings(self._settings_path, with_goal(settings_to_update(self._settings_path), goal))
            except OSError as exc:
                log_exception("ERROR_GUARDANDO_AJUSTES", exc)
                return f"No se pudo guardar el objetivo:\n{exc}"
            return ""

    def _save_record(self, record: dict) -> str:
        """Guarda la partida la primera del historial. Devuelve el aviso si falla."""
        self._records = trim_history([record, *self._records])
        try:
            save_history(self._history_path, self._records)
        except OSError as exc:
            log_exception("ERROR_GUARDANDO_HISTORIAL", exc)
            return f"No se pudo guardar el historial:\n{exc}"
        return ""

    def _best(self) -> float | None:
        """Tu mejor ppm con lo elegido."""
        chosen = self._preferences
        length = int(chosen.duration if chosen.mode == MODES[1] else chosen.phrase_count)
        return previous_best(self._records, chosen.mode, chosen.level, chosen.accents, length)

    def _rival(self) -> dict | None:
        """Contra quien se corre en la recreativa: tu record o, sin el, tu objetivo."""
        best, goal = self._best(), self._goal()
        if best:
            return {"name": "Récord", "ppm": best}
        return {"name": "Objetivo", "ppm": goal.ppm} if goal else None

    def _overview(self) -> dict:
        goal = self._goal()
        return {
            "best": self._best(),
            "goal": {"ppm": goal.ppm, "accuracy": goal.accuracy} if goal else None,
            "done": self._done_info(),
        }

    def _done_info(self) -> dict:
        """Frases completadas del bloque elegido y cuantas tiene."""
        chosen = self._preferences
        total = len(phrases_for(chosen.level, chosen.accents))
        deck = self._done.get(deck_key(chosen.level, phrase_variant(chosen.accents)), frozenset())
        return {"count": done_count(deck, total), "total": total}

    def _goal(self) -> Goal | None:
        return goal_from_settings(read_settings(self._settings_path))

    def _goal_info(self, record: dict) -> dict | None:
        """Si la partida cumple el objetivo y, si no, que le ha faltado."""
        goal = self._goal()
        if goal is None:
            return None
        lacking = []
        if history_ppm(record) < goal.ppm:
            lacking.append("ritmo")
        if record_accuracy(record) < goal.accuracy:
            lacking.append("precisión")
        return {
            "ppm": goal.ppm,
            "accuracy": goal.accuracy,
            "met": meets_goal(record, goal.ppm, goal.accuracy),
            "lacking": lacking,
        }

    def _load_history(self) -> list[dict]:
        """Carga el historial y aparta el fichero si no se puede leer.

        Un historial ilegible no puede quedarse donde esta: la primera partida
        que se termine lo reescribe con lo unico que hay en memoria. Se renombra
        a `.bak`, se deja en el log y se avisa en pantalla, porque el log no lo
        lee nadie mientras juega.
        """
        try:
            return read_history(self._history_path)
        except UnreadableHistory as exc:
            backup = quarantine_file(self._history_path)
            log_warning("HISTORIAL_NO_LEIDO", f"{self._history_path} | {exc} | copia={backup or 'no'}")
            if backup is None:
                self._warnings.append(
                    "El historial de partidas no se ha podido leer y tampoco se ha podido "
                    f"apartar una copia:\n{self._history_path}\n\n"
                    "El juego arranca sin historial, pero la próxima partida que termines "
                    "va a sobrescribir el fichero. Sácalo de la carpeta si quieres conservarlo."
                )
            else:
                self._warnings.append(
                    "El historial de partidas no se ha podido leer y se empieza de cero.\n\n"
                    f"El fichero anterior se ha guardado como:\n{backup.name}\n\n"
                    "No se ha borrado nada: puedes abrirlo con un editor de texto para "
                    "recuperar lo que hubiera dentro."
                )
            return []

    def _load_settings(self) -> dict:
        """Carga los ajustes y aparta el fichero si no se puede leer.

        Por lo mismo que el historial: dentro van las frases completadas, y la
        primera partida que se termine lo reescribe.
        """
        try:
            return load_settings(self._settings_path)
        except UnreadableSettings as exc:
            backup = quarantine_file(self._settings_path)
            log_warning("AJUSTES_NO_LEIDOS", f"{self._settings_path} | {exc} | copia={backup or 'no'}")
            if backup is None:
                self._settings_blocked = True
                self._warnings.append(
                    "Los ajustes no se han podido leer y tampoco se ha podido apartar una "
                    f"copia:\n{self._settings_path}\n\n"
                    "Puedes jugar, pero hasta que vuelvas a abrir el juego no se guardarán "
                    "las frases completadas ni lo que elijas, para no sobrescribir el fichero."
                )
            else:
                self._warnings.append(
                    "Los ajustes no se han podido leer y se empieza de cero: el objetivo, lo "
                    "elegido y las frases completadas.\n\n"
                    f"El fichero anterior se ha guardado como:\n{backup.name}\n\n"
                    "No se ha borrado nada: puedes abrirlo con un editor de texto para "
                    "recuperar lo que hubiera dentro."
                )
            return {}

    @staticmethod
    def _log_result(result: SessionResult) -> None:
        """Deja la partida terminada en `info.log` con su puntuacion."""
        log_event(
            "PARTIDA_FINALIZADA",
            modo=result.mode,
            dificultad=result.level,
            tildes="si" if result.accents else "no",
            ppm=f"{result.ppm:.1f}",
            precision=f"{result.accuracy:.1f}%",
            errores=result.errors,
            pulsaciones=result.keystrokes,
            frases=result.completed_phrases,
            duracion=f"{result.duration_seconds:.1f}s",
            completa="si" if result.completed else "no",
        )
