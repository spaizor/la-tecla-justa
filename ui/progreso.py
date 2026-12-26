"""Ventana de progresion: la evolucion del historial, no la ultima partida.

Vive fuera de `ui/app.py` porque la ventana principal ya era una clase con todo
dentro. Aqui solo se pinta: los numeros salen de `core/estadisticas.py`.

La grafica es un `tk.Canvas` dibujado a mano, no una libreria. El juego no tiene
ninguna dependencia de ejecucion y se empaqueta con PyInstaller: meter
matplotlib por una linea y unos ejes multiplicaria el `.exe` por diez.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox, ttk

from core.ajustes import (
    GOAL_ACCURACY_RANGE,
    GOAL_PPM_RANGE,
    Goal,
    goal_from_settings,
    read_settings,
    save_settings,
    settings_to_update,
    valid_goal,
    with_goal,
)
from core.estadisticas import (
    GOAL_WINDOW,
    SMOOTH_WINDOW,
    WEAK_KEY_MIN_PRESSES,
    accuracy_series,
    available_levels,
    available_modes,
    filter_records,
    goal_hits,
    has_key_data,
    key_label,
    key_totals,
    moving_average,
    ppm_series,
    stats_by_mode,
    summarize,
    trend,
    weak_keys,
)
from core.frases import PHRASE_LEVELS, level_key, level_label, phrase_variant, phrases_for
from core.sorteo import deck_key, done_count, done_from_settings
from ui import theme
from ui.ventana import fit_window, px, wrap_to_width
from utils.logger_config import log_event, log_exception
from utils.textos import count_text

ALL_LABEL = "Todos"
# Filtro de tildes: el texto del desplegable y lo que pide a `filter_records`.
ACCENTS_FILTER = {"Todas": None, "Sin tildes": False, "Con tildes": True}
# La columna de tildes del desglose. El total y las partidas sin el dato, vacio.
ACCENTS_CELL = {True: "Sí", False: "No", None: ""}
# Medidas al 100 % de escala, con el mismo criterio que la ventana principal.
WINDOW_SIZE = (1400, 880)
WINDOW_MIN_SIZE = (1235, 585)
# Lo que proponen las casillas mientras no haya objetivo guardado. Es solo un
# punto de partida: no cuenta como objetivo hasta que se pulsa `Fijar`.
SUGGESTED_GOAL = Goal(ppm=50.0, accuracy=95.0)
GOAL_LINE = theme.OK_GREEN
# Las dos metricas que se pueden mirar. El texto es la clave del desplegable y
# el valor dice de que serie sale la linea y como se rotula el eje.
METRICS = {
    "Ritmo (ppm)": ("ppm", "ppm"),
    "Precisión (%)": ("accuracy", "%"),
}
# La grafica pinta **las dos**: el desplegable elige cual manda (eje izquierdo,
# linea gruesa, tendencia y tarjetas) y la otra va detras con su propia escala
# en el eje derecho. En mecanografia las dos medidas van juntas y por separado
# enganan: subir a 70 ppm bajando al 85% de precision es ir peor, no mejor, y
# con una sola linea en pantalla eso no se ve.
PRIMARY_RAW_LINE = theme.CURSOR_BG
PRIMARY_LINE = theme.BLUE
SECOND_LINE = theme.WARN
# Margenes de la grafica dentro del lienzo. Los laterales son el ancho que
# piden las etiquetas de cada eje; arriba cabe la leyenda y abajo, las fechas.
PAD_LEFT = 58
PAD_RIGHT = 46
PAD_TOP = 34
PAD_BOTTOM = 34
GRID_LINES = 4


def series_for(kind: str, records: list[dict]) -> list[float]:
    """Serie de una metrica, de la partida mas antigua a la mas reciente."""
    return accuracy_series(records) if kind == "accuracy" else ppm_series(records)


def unit_for(kind: str) -> str:
    """Rotulo de la unidad de una metrica: `ppm` o `%`."""
    return next(unit for key, unit in METRICS.values() if key == kind)


def parse_number(text: str) -> float | None:
    """Numero escrito en una casilla, con coma o punto decimal y sin el `%`."""
    try:
        return float(text.strip().rstrip("%").strip().replace(",", "."))
    except ValueError:
        return None


def format_number(value: float) -> str:
    """`60` en vez de `60.0`, pero `97.5` si lleva decimales."""
    return f"{value:g}"


def scale_for(values: list[float]) -> tuple[float, float]:
    """Extremo inferior y recorrido con los que dibujar una serie.

    Una sola partida, o varias con el mismo valor, dejarian el recorrido a cero
    y la division por la escala reventaria: se abre un margen antes de escalar.
    """
    low = min(values)
    high = max(values)
    if high - low < 1e-9:
        low -= 1.0
        high += 1.0
    margin = (high - low) * 0.1
    return low - margin, (high - low) + margin * 2


class ProgressWindow(tk.Toplevel):
    """Grafica de evolucion y desglose por modo y dificultad."""

    def __init__(
        self,
        parent: tk.Misc,
        records: list[dict],
        settings_path: Path,
        on_goal_change: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        # Una copia: la ventana filtra y ordena a su aire y no debe tocar el
        # historial vivo de la aplicacion.
        self.records = list(records)
        self.settings_path = settings_path
        # La tabla de la ventana principal colorea las partidas segun el objetivo.
        self.on_goal_change = on_goal_change
        settings = read_settings(settings_path)
        self.goal = goal_from_settings(settings)
        self.done_phrases = done_from_settings(settings)

        self.title("La Tecla Justa - Progresión")
        fit_window(self, WINDOW_SIZE, WINDOW_MIN_SIZE)
        self.configure(bg=theme.BACKGROUND)
        self.transient(parent)
        self.bind("<Escape>", lambda _event: self.destroy())
        self.grab_set()
        # Sin el foco aqui, Escape no llegaria hasta haber hecho clic dentro.
        self.focus_set()

        self.mode_var = tk.StringVar(value=ALL_LABEL)
        self.level_var = tk.StringVar(value=ALL_LABEL)
        self.accents_var = tk.StringVar(value=next(iter(ACCENTS_FILTER)))
        self.metric_var = tk.StringVar(value="Ritmo (ppm)")
        self.trend_var = tk.StringVar(value="")
        self.goal_var = tk.StringVar(value="")
        self.keys_note_var = tk.StringVar(value="")
        shown_goal = self.goal or SUGGESTED_GOAL
        self.goal_ppm_var = tk.StringVar(value=format_number(shown_goal.ppm))
        self.goal_accuracy_var = tk.StringVar(value=format_number(shown_goal.accuracy))
        self.card_vars = {
            "partidas": tk.StringVar(value="0"),
            "media": tk.StringVar(value="0.0"),
            "mejor": tk.StringVar(value="0.0"),
            "precision": tk.StringVar(value="0.0%"),
        }

        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=px(14), style="Root.TFrame")
        root.pack(fill="both", expand=True)
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(2, weight=3)
        root.grid_rowconfigure(3, weight=2)

        filters = ttk.Frame(root, padding=px(12), style="Panel.TFrame")
        filters.grid(row=0, column=0, sticky="ew")

        ttk.Label(filters, text="Progresión", style="Section.TLabel").grid(row=0, column=0, sticky="w")

        # Los filtros no son un adorno: el ppm de `Facil` sin tildes y el de
        # `Dificil` con ellas no son la misma medida, y mezclarlos da una linea
        # que solo cuenta a que nivel jugaste ese dia.
        ttk.Label(filters, text="Modo", style="Info.TLabel").grid(row=0, column=1, sticky="e", padx=px(20, 6))
        self.mode_box = ttk.Combobox(
            filters,
            textvariable=self.mode_var,
            state="readonly",
            width=14,
            values=[ALL_LABEL, *available_modes(self.records)],
        )
        self.mode_box.grid(row=0, column=2, sticky="w")

        ttk.Label(filters, text="Nivel", style="Info.TLabel").grid(row=0, column=3, sticky="e", padx=px(16, 6))
        self.level_box = ttk.Combobox(
            filters,
            textvariable=self.level_var,
            state="readonly",
            width=12,
            values=[ALL_LABEL, *(level_label(level) for level in available_levels(self.records))],
        )
        self.level_box.grid(row=0, column=4, sticky="w")

        ttk.Label(filters, text="Tildes", style="Info.TLabel").grid(row=0, column=5, sticky="e", padx=px(16, 6))
        self.accents_box = ttk.Combobox(
            filters,
            textvariable=self.accents_var,
            state="readonly",
            width=12,
            values=list(ACCENTS_FILTER),
        )
        self.accents_box.grid(row=0, column=6, sticky="w")

        ttk.Label(filters, text="Métrica", style="Info.TLabel").grid(row=0, column=7, sticky="e", padx=px(16, 6))
        self.metric_box = ttk.Combobox(
            filters,
            textvariable=self.metric_var,
            state="readonly",
            width=16,
            values=list(METRICS),
        )
        self.metric_box.grid(row=0, column=8, sticky="w")

        # El boton va en la fila de los filtros y no en un pie propio: en una
        # pantalla baja, esa linea se la quitaba a la grafica.
        filters.grid_columnconfigure(9, weight=1)
        ttk.Button(filters, text="Cerrar", command=self.destroy).grid(row=0, column=9, sticky="e")

        for box in (self.mode_box, self.level_box, self.accents_box, self.metric_box):
            box.bind("<<ComboboxSelected>>", self._on_filter_change)

        cards = ttk.Frame(root, style="Root.TFrame")
        cards.grid(row=1, column=0, sticky="ew", pady=px(12, 0))
        card_defs = [
            ("partidas", "Partidas"),
            ("media", "Ppm medio"),
            ("mejor", "Mejor ppm"),
            ("precision", "Precisión media"),
        ]
        for index, (key, title) in enumerate(card_defs):
            cards.grid_columnconfigure(index, weight=1)
            card = ttk.Frame(cards, padding=px(10, 6), style="Metric.TFrame")
            card.grid(row=0, column=index, sticky="ew", padx=px(0 if index == 0 else 8, 0))
            # Titulo y valor en la misma linea, por lo mismo: ahorrar alto.
            card.grid_columnconfigure(1, weight=1)
            ttk.Label(card, text=title, style="MetricTitle.TLabel").grid(row=0, column=0, sticky="w")
            ttk.Label(card, textvariable=self.card_vars[key], style="MetricValue.TLabel").grid(
                row=0,
                column=1,
                sticky="e",
            )

        chart_panel = ttk.Frame(root, padding=px(12), style="Panel.TFrame")
        chart_panel.grid(row=2, column=0, sticky="nsew", pady=px(12, 0))
        chart_panel.grid_columnconfigure(0, weight=1)
        chart_panel.grid_rowconfigure(2, weight=1)

        ttk.Label(chart_panel, textvariable=self.trend_var, style="Info.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(chart_panel, textvariable=self.goal_var, style="Info.TLabel").grid(
            row=1,
            column=0,
            sticky="w",
            pady=px(4, 0),
        )
        self._build_goal_controls(chart_panel).grid(row=0, column=1, rowspan=2, sticky="e", padx=px(12, 0))

        self.canvas = tk.Canvas(
            chart_panel,
            bg=theme.INPUT_BG,
            highlightthickness=0,
            borderwidth=0,
            height=px(130),
        )
        self.canvas.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=px(8, 0))
        # El lienzo no sabe su tamano hasta que Tk lo coloca, y ademas la
        # ventana se puede estirar: la grafica se redibuja en cada cambio de
        # geometria en vez de calcularse una vez con medidas que aun no valen.
        self.canvas.bind("<Configure>", lambda _event: self._draw_chart())

        bottom = ttk.Frame(root, style="Root.TFrame")
        bottom.grid(row=3, column=0, sticky="nsew", pady=px(12, 0))
        # Los pesos reparten lo que sobra y lo que falta: por eso los tres los
        # llevan, para que ninguna tabla se quede sin sitio en una ventana estrecha.
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)
        bottom.grid_columnconfigure(2, weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        table_panel = ttk.Frame(bottom, padding=px(12), style="Panel.TFrame")
        table_panel.grid(row=0, column=0, sticky="nsew")
        table_panel.grid_columnconfigure(0, weight=1)
        table_panel.grid_rowconfigure(1, weight=1)

        ttk.Label(table_panel, text="Desglose por modo, dificultad y tildes", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )

        columns = ("grupo", "tildes", "partidas", "ppm_medio", "ppm_mejor", "precision", "errores")
        # Las dos de ppm van con una palabra para que quepa la de tildes: entre
        # las tres tablas no sobra ancho (ver `WINDOW_MIN_SIZE`).
        headings = [
            ("grupo", "GRUPO", 112),
            ("tildes", "TILDES", 58),
            ("partidas", "PARTIDAS", 74),
            ("ppm_medio", "PPM", 54),
            ("ppm_mejor", "MEJOR", 60),
            ("precision", "PRECISIÓN", 82),
            ("errores", "ERRORES", 70),
        ]
        self.table = ttk.Treeview(table_panel, columns=columns, show="headings", height=3)
        self.table.grid(row=1, column=0, sticky="nsew", pady=px(8, 0))
        for name, title, width in headings:
            self.table.heading(name, text=title)
            self.table.column(name, width=px(width), minwidth=px(50), anchor="center", stretch=True)

        scroll_y = ttk.Scrollbar(table_panel, orient="vertical", command=self.table.yview)
        scroll_y.grid(row=1, column=1, sticky="ns", pady=px(8, 0))
        self.table.configure(yscrollcommand=scroll_y.set)

        self._build_keys_panel(bottom).grid(row=0, column=1, sticky="nsew", padx=px(12, 0))
        self._build_pending_panel(bottom).grid(row=0, column=2, sticky="nsew", padx=px(12, 0))

    def _build_goal_controls(self, parent: tk.Misc) -> ttk.Frame:
        """Casillas del objetivo, a la derecha de la tendencia."""
        box = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(box, text="Objetivo", style="Info.TLabel").grid(row=0, column=0, padx=px(0, 6))
        ttk.Spinbox(
            box,
            textvariable=self.goal_ppm_var,
            from_=GOAL_PPM_RANGE[0],
            to=GOAL_PPM_RANGE[1],
            increment=1,
            width=5,
        ).grid(row=0, column=1)
        ttk.Label(box, text="ppm con", style="Info.TLabel").grid(row=0, column=2, padx=px(6))
        ttk.Spinbox(
            box,
            textvariable=self.goal_accuracy_var,
            from_=GOAL_ACCURACY_RANGE[0],
            to=GOAL_ACCURACY_RANGE[1],
            increment=0.5,
            width=5,
        ).grid(row=0, column=3)
        ttk.Label(box, text="%", style="Info.TLabel").grid(row=0, column=4, padx=px(4, 10))
        ttk.Button(box, text="Fijar", command=self._save_goal).grid(row=0, column=5)
        ttk.Button(box, text="Quitar", style="Secondary.TButton", command=self._clear_goal).grid(
            row=0,
            column=6,
            padx=px(6, 0),
        )
        return box

    def _build_keys_panel(self, parent: tk.Misc) -> ttk.Frame:
        """Tabla de teclas flojas, al lado del desglose y con los mismos filtros."""
        panel = ttk.Frame(parent, padding=px(12), style="Panel.TFrame")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        ttk.Label(panel, text="Teclas flojas", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        note = ttk.Label(
            panel,
            textvariable=self.keys_note_var,
            style="Info.TLabel",
            wraplength=px(300),
            justify="left",
        )
        note.grid(row=1, column=0, columnspan=2, sticky="ew", pady=px(4, 0))
        wrap_to_width(note)

        headings = [
            ("tecla", "TECLA", 62),
            ("fallos", "FALLOS", 62),
            ("pulsaciones", "PULSACIONES", 102),
            ("tasa", "% FALLO", 70),
        ]
        self.keys_table = ttk.Treeview(
            panel,
            columns=[name for name, _title, _width in headings],
            show="headings",
            height=3,
        )
        self.keys_table.grid(row=2, column=0, sticky="nsew", pady=px(8, 0))
        for name, title, width in headings:
            self.keys_table.heading(name, text=title)
            self.keys_table.column(name, width=px(width), minwidth=px(44), anchor="center", stretch=True)

        scroll_y = ttk.Scrollbar(panel, orient="vertical", command=self.keys_table.yview)
        scroll_y.grid(row=2, column=1, sticky="ns", pady=px(8, 0))
        self.keys_table.configure(yscrollcommand=scroll_y.set)
        return panel

    def _build_pending_panel(self, parent: tk.Misc) -> ttk.Frame:
        """Frases completadas sin errores por bloque (casilla «Solo frases pendientes»).

        No depende de los filtros: no sale del historial sino de `ajustes.json`,
        y los bloques son nivel y tildes, que es como se cuentan.
        """
        panel = ttk.Frame(parent, padding=px(12), style="Panel.TFrame")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        ttk.Label(panel, text="Frases completadas", style="Section.TLabel").grid(row=0, column=0, sticky="w")

        headings = [
            ("bloque", "BLOQUE", 130),
            ("completadas", "HECHAS", 66),
            ("porcentaje", "%", 46),
        ]
        table = ttk.Treeview(
            panel,
            columns=[name for name, _title, _width in headings],
            show="headings",
            height=3,
        )
        table.grid(row=1, column=0, sticky="nsew", pady=px(8, 0))
        for name, title, width in headings:
            table.heading(name, text=title)
            table.column(name, width=px(width), minwidth=px(40), anchor="center", stretch=True)

        scroll_y = ttk.Scrollbar(panel, orient="vertical", command=table.yview)
        scroll_y.grid(row=1, column=1, sticky="ns", pady=px(8, 0))
        table.configure(yscrollcommand=scroll_y.set)

        for accents in (False, True):
            for level in PHRASE_LEVELS:
                pool = phrases_for(level, accents)
                key = deck_key(level, phrase_variant(accents))
                done = done_count(self.done_phrases.get(key, frozenset()), len(pool))
                percent = done / len(pool) * 100 if pool else 0.0
                bloque = f"{level_label(level)} {'con' if accents else 'sin'} tildes"
                table.insert("", "end", values=(bloque, f"{done}/{len(pool)}", f"{percent:.0f}%"))
        return panel

    def _on_filter_change(self, _event: tk.Event | None = None) -> None:
        self._refresh()

    def _selected_records(self) -> list[dict]:
        mode = "" if self.mode_var.get() == ALL_LABEL else self.mode_var.get()
        level = "" if self.level_var.get() == ALL_LABEL else level_key(self.level_var.get())
        return filter_records(self.records, mode, level, ACCENTS_FILTER[self.accents_var.get()])

    def _refresh(self) -> None:
        records = self._selected_records()
        stats = summarize(records)

        total = len(self.records)
        # Con el filtro puesto, cuantas pasan y de cuantas.
        self.card_vars["partidas"].set(str(total) if stats.games == total else f"{stats.games} de {total}")
        self.card_vars["media"].set(f"{stats.ppm_avg:.1f}")
        self.card_vars["mejor"].set(f"{stats.ppm_best:.1f}")
        self.card_vars["precision"].set(f"{stats.accuracy_avg:.1f}%")

        self._refresh_trend(records)
        self._refresh_goal(records)
        self._refresh_table(records)
        self._refresh_keys(records)
        self._draw_chart()

    def _refresh_trend(self, records: list[dict]) -> None:
        values = self._series(records)
        if len(values) < SMOOTH_WINDOW * 2:
            faltan = SMOOTH_WINDOW * 2 - len(values)
            verbo = "Falta" if faltan == 1 else "Faltan"
            self.trend_var.set(f"{verbo} {count_text(faltan, 'partida', 'partidas')} para poder comparar tramos.")
            return

        unit = METRICS[self.metric_var.get()][1]
        delta = trend(values)
        if delta > 0:
            sentido = "mejor"
        elif delta < 0:
            sentido = "peor"
        else:
            sentido = "igual"
        self.trend_var.set(
            f"Las últimas {SMOOTH_WINDOW} partidas van {abs(delta):.1f} {unit} {sentido} "
            f"que las {SMOOTH_WINDOW} anteriores."
        )

    def _refresh_goal(self, records: list[dict]) -> None:
        if self.goal is None:
            self.goal_var.set("Sin objetivo: escribe un ritmo y una precisión y pulsa Fijar.")
            return

        goal_text = (
            f"Objetivo {format_number(self.goal.ppm)} ppm con "
            f"{format_number(self.goal.accuracy)}% de precisión"
        )
        hits, total = goal_hits(records, self.goal.ppm, self.goal.accuracy)
        if total == 0:
            self.goal_var.set(f"{goal_text}: no hay partidas en el filtro.")
            return
        # Con menos partidas que la ventana, «las ultimas 10» seria mentira.
        partidas = count_text(total, "partida", "partidas")
        tramo = f"las últimas {partidas}" if total == GOAL_WINDOW else partidas
        self.goal_var.set(f"{goal_text}: cumplido en {hits} de {tramo} del filtro.")

    def _save_goal(self) -> None:
        ppm = parse_number(self.goal_ppm_var.get())
        accuracy = parse_number(self.goal_accuracy_var.get())
        if ppm is None or accuracy is None or not valid_goal(ppm, accuracy):
            self.goal_var.set(
                f"El objetivo tiene que ser un ritmo de {format_number(GOAL_PPM_RANGE[0])} a "
                f"{format_number(GOAL_PPM_RANGE[1])} ppm y una precisión de "
                f"{format_number(GOAL_ACCURACY_RANGE[0])} a {format_number(GOAL_ACCURACY_RANGE[1])}%."
            )
            return

        goal = Goal(ppm, accuracy)
        if self._store_goal(goal):
            log_event("OBJETIVO_FIJADO", ppm=format_number(ppm), precision=f"{format_number(accuracy)}%")

    def _clear_goal(self) -> None:
        if self.goal is None:
            return
        if self._store_goal(None):
            log_event("OBJETIVO_QUITADO")

    def _store_goal(self, goal: Goal | None) -> bool:
        """Guarda o quita el objetivo y repinta. Devuelve si se pudo guardar.

        Se relee el fichero antes de escribir para no pisar otros ajustes que
        pudiera tener: `with_goal` solo toca la clave del objetivo.
        """
        try:
            settings = with_goal(settings_to_update(self.settings_path), goal)
            save_settings(self.settings_path, settings)
        except OSError as exc:
            log_exception("ERROR_GUARDANDO_AJUSTES", exc)
            messagebox.showerror("La Tecla Justa", f"No se pudo guardar el objetivo:\n{exc}", parent=self)
            return False

        self.goal = goal
        if goal is not None:
            # Las casillas se quedan con el valor ya normalizado: `97,5` pasa a `97.5`.
            self.goal_ppm_var.set(format_number(goal.ppm))
            self.goal_accuracy_var.set(format_number(goal.accuracy))
        self._refresh()
        self.on_goal_change()
        return True

    def _goal_value(self, kind: str) -> float | None:
        """Cifra del objetivo para una metrica, o `None` si no hay objetivo."""
        if self.goal is None:
            return None
        return self.goal.accuracy if kind == "accuracy" else self.goal.ppm

    def _refresh_keys(self, records: list[dict]) -> None:
        for item in self.keys_table.get_children():
            self.keys_table.delete(item)

        with_data = [item for item in records if has_key_data(item)]
        if not with_data:
            self.keys_note_var.set("Ninguna partida del filtro guarda aún el recuento por tecla.")
            return

        weak = weak_keys(key_totals(with_data))
        # Las partidas de antes del recuento por tecla no cuentan, y conviene
        # que se vea: la tabla puede salir de muchas menos partidas que el resto.
        partidas = (
            f"{count_text(len(with_data), 'partida', 'partidas')} con datos."
            if len(with_data) == len(records)
            else f"{len(with_data)} de {count_text(len(records), 'partida', 'partidas')} con datos."
        )
        if not weak:
            self.keys_note_var.set(
                f"Ninguna tecla con fallos y {WEAK_KEY_MIN_PRESSES} pulsaciones o más. {partidas}"
            )
            return

        self.keys_note_var.set(f"Por tasa de fallo, mínimo {WEAK_KEY_MIN_PRESSES} pulsaciones. {partidas}")
        for item in weak:
            self.keys_table.insert(
                "",
                tk.END,
                values=(key_label(item.key), item.misses, item.presses, f"{item.miss_rate:.1f}%"),
            )

    def _series(self, records: list[dict]) -> list[float]:
        """Serie de la metrica elegida en el desplegable."""
        return series_for(self._metric_kind(), records)

    def _metric_kind(self) -> str:
        """Clave de la metrica que manda: `ppm` o `accuracy`."""
        return METRICS[self.metric_var.get()][0]

    def _refresh_table(self, records: list[dict]) -> None:
        for item in self.table.get_children():
            self.table.delete(item)

        groups = stats_by_mode(records)
        if len(groups) > 1:
            # El total va al final para que se lea como el cierre del desglose
            # y no como un grupo mas. Con un solo grupo seria la misma fila dos
            # veces.
            groups = [*groups, summarize(records, "TOTAL")]

        for group in groups:
            self.table.insert(
                "",
                tk.END,
                values=(
                    group.label,
                    ACCENTS_CELL[group.accents],
                    group.games,
                    f"{group.ppm_avg:.1f}",
                    f"{group.ppm_best:.1f}",
                    f"{group.accuracy_avg:.1f}%",
                    group.errors_total,
                ),
            )

    def _draw_chart(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        width = canvas.winfo_width()
        height = canvas.winfo_height()
        # Antes del primer `<Configure>` el lienzo mide 1x1: no hay donde pintar
        # y las cuentas de escala saldrian negativas.
        pad_left, pad_right, pad_top, pad_bottom = px(PAD_LEFT, PAD_RIGHT, PAD_TOP, PAD_BOTTOM)
        if width < pad_left + pad_right + 40 or height < pad_top + pad_bottom + 40:
            return

        records = self._selected_records()
        kind = self._metric_kind()
        second_kind = "accuracy" if kind == "ppm" else "ppm"
        values = self._series(records)
        if not values:
            canvas.create_text(
                width // 2,
                height // 2,
                text=(
                    "No hay partidas que encajen con el filtro."
                    if self.records
                    else "Todavía no hay partidas completas de las que ver la progresión."
                ),
                fill=theme.TEXT_MUTED,
                font=("Segoe UI", 11),
            )
            return

        # La otra metrica sale de las mismas partidas, asi que las dos series
        # tienen el mismo largo y comparten los puntos del eje horizontal.
        second_values = series_for(second_kind, records)

        plot_left = pad_left
        plot_right = width - pad_right
        plot_top = pad_top
        plot_bottom = height - pad_bottom

        # Cada serie con su escala: el ppm y el porcentaje no se pueden meter en
        # un mismo eje sin que uno de los dos quede aplastado contra un borde.
        # El objetivo entra en la escala de la principal: si esta por encima de
        # la mejor marca, que es lo normal, la linea quedaria fuera del dibujo.
        goal_value = self._goal_value(kind)
        low, span = scale_for(values if goal_value is None else [*values, goal_value])
        second_low, second_span = scale_for(second_values)

        def y_for(value: float) -> float:
            return plot_bottom - (value - low) / span * (plot_bottom - plot_top)

        def second_y_for(value: float) -> float:
            return plot_bottom - (value - second_low) / second_span * (plot_bottom - plot_top)

        def x_for(index: int) -> float:
            if len(values) == 1:
                return (plot_left + plot_right) / 2
            return plot_left + index / (len(values) - 1) * (plot_right - plot_left)

        unit = METRICS[self.metric_var.get()][1]
        second_unit = unit_for(second_kind)
        # La rejilla vale para las dos: cada linea es la misma fraccion del
        # recorrido de su serie, y por eso cada lado lleva sus propios numeros.
        for step in range(GRID_LINES + 1):
            fraction = step / GRID_LINES
            y = y_for(low + span * fraction)
            canvas.create_line(plot_left, y, plot_right, y, fill=theme.ACCENT)
            canvas.create_text(
                plot_left - px(8),
                y,
                text=f"{low + span * fraction:.0f}",
                anchor="e",
                fill=theme.TEXT_MUTED,
                font=("Segoe UI", 8),
            )
            canvas.create_text(
                plot_right + px(8),
                y,
                text=f"{second_low + second_span * fraction:.0f}",
                anchor="w",
                fill=SECOND_LINE,
                font=("Segoe UI", 8),
            )

        canvas.create_line(plot_left, plot_top, plot_left, plot_bottom, fill=theme.BORDER)
        canvas.create_line(plot_right, plot_top, plot_right, plot_bottom, fill=theme.BORDER)
        canvas.create_line(plot_left, plot_bottom, plot_right, plot_bottom, fill=theme.BORDER)

        if goal_value is not None:
            # Solo la cifra de la metrica que manda: la otra tiene su propia
            # escala a la derecha y dos lineas horizontales se confundirian. Lo
            # de cumplir las dos a la vez lo cuenta el texto de encima.
            goal_y = y_for(goal_value)
            canvas.create_line(plot_left, goal_y, plot_right, goal_y, fill=GOAL_LINE, dash=(6, 4))
            canvas.create_text(
                plot_left + px(6),
                goal_y - px(3),
                text=f"Objetivo {format_number(goal_value)} {unit}",
                anchor="sw",
                fill=GOAL_LINE,
                font=("Segoe UI", 8),
            )

        # Las fechas van solo en los extremos: con veinte o mas partidas, una
        # etiqueta por punto se solapa y no se lee ninguna.
        ordered = list(reversed(records))
        canvas.create_text(
            plot_left,
            plot_bottom + px(14),
            text=str(ordered[0].get("timestamp", "-")),
            anchor="w",
            fill=theme.TEXT_MUTED,
            font=("Segoe UI", 8),
        )
        if len(ordered) > 1:
            canvas.create_text(
                plot_right,
                plot_bottom + px(14),
                text=str(ordered[-1].get("timestamp", "-")),
                anchor="e",
                fill=theme.TEXT_MUTED,
                font=("Segoe UI", 8),
            )

        if len(values) > 1:
            # La segunda metrica va debajo de todo y solo suavizada: es el
            # contrapunto de la principal, no el detalle partida a partida, y
            # cruda ademas se enredaria con la otra linea.
            second_smooth = moving_average(second_values)
            second_points = [
                coord for index, value in enumerate(second_smooth) for coord in (x_for(index), second_y_for(value))
            ]
            canvas.create_line(*second_points, fill=SECOND_LINE, width=px(1), dash=(4, 3), smooth=True)

            raw_points = [coord for index, value in enumerate(values) for coord in (x_for(index), y_for(value))]
            canvas.create_line(*raw_points, fill=PRIMARY_RAW_LINE, width=px(1))

            # La media movil es la que responde a «voy mejorando?»: la linea
            # cruda salta demasiado de una partida a otra para verlo.
            smooth = moving_average(values)
            smooth_points = [coord for index, value in enumerate(smooth) for coord in (x_for(index), y_for(value))]
            canvas.create_line(*smooth_points, fill=PRIMARY_LINE, width=px(2), smooth=True)

        best_index = values.index(max(values))
        for index, value in enumerate(values):
            x = x_for(index)
            y = y_for(value)
            color = theme.OK_GREEN if index == best_index else theme.TEXT_SOFT
            radius = px(4 if index == best_index else 2)
            canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=color, outline="")

        # Leyenda arriba a la izquierda y ultimo valor a la derecha, los dos
        # fuera del area de dibujo para no cruzarse con las lineas.
        legend_y = plot_top - px(16)
        legend_x = plot_left
        for label, color, side in (
            (self._label_of(kind), PRIMARY_LINE, "izq."),
            (f"{self._label_of(second_kind)}, media móvil", SECOND_LINE, "der."),
        ):
            canvas.create_line(legend_x, legend_y, legend_x + px(16), legend_y, fill=color, width=px(2))
            text = canvas.create_text(
                legend_x + px(22),
                legend_y,
                text=f"{label} ({side})",
                anchor="w",
                fill=theme.TEXT_SOFT,
                font=("Segoe UI", 8),
            )
            legend_x = canvas.bbox(text)[2] + px(18)

        canvas.create_text(
            plot_right,
            legend_y,
            text=(
                f"Última: {values[-1]:.1f} {unit} con {second_values[-1]:.1f} {second_unit}"
                f"   Mejor: {max(values):.1f} {unit}"
            ),
            anchor="e",
            fill=theme.TEXT_SOFT,
            font=("Segoe UI", 9),
        )

    def _label_of(self, kind: str) -> str:
        """Texto del desplegable que le corresponde a una clave de metrica."""
        return next(label for label, (key, _unit) in METRICS.items() if key == kind)
