"""Ventana principal de La Tecla Justa.

La mecanica que manda sobre todo lo demas: **la tecla equivocada no escribe**.
Se apunta como error, destella en rojo el caracter en el que te has trabado y el
cursor no avanza. No hay caja donde teclear: se escribe sobre la propia frase,
que el programa pinta en verde hasta donde has llegado, asi que lo entregado es
siempre un prefijo correcto de la frase.
"""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from core.ajustes import Goal, goal_from_settings, read_settings, save_settings
from core.estadisticas import key_label, key_totals, meets_goal, most_missed, previous_best, record_accuracy
from core.frases import PHRASE_LEVELS, phrase_variant, phrases_for
from core.historial import (
    HISTORY_LIMIT,
    HISTORY_VIEW_LIMIT,
    UnreadableHistory,
    complete_records,
    duration_label,
    history_ppm,
    is_complete,
    mode_label,
    quarantine_history,
    read_history,
    record_from_result,
    save_history,
    trim_history,
)
from core.metricas import (
    SessionResult,
    SessionTally,
    accuracy_percent,
    is_typing_char,
    session_is_complete,
    words_per_minute,
)
from core.sorteo import (
    deck_key,
    done_count,
    done_from_settings,
    mark_done,
    pick_phrase,
    seen_from_settings,
    with_done,
    with_seen,
)
from ui import theme
from ui.progreso import ProgressWindow
from utils.logger_config import log_event, log_exception, log_warning
from utils.paths import APP_DIR, HISTORY_PATH, SETTINGS_PATH, can_write, resource_path
from utils.readme import read_readme
from utils.version import APP_VERSION

APP_TITLE = "La Tecla Justa"
ICON_FILE = "icono.ico"
# La ventana da de si lo que pide la tabla del historial: siete columnas mas su
# barra de desplazamiento en el panel derecho, que se lleva dos quintos del ancho.
APP_SIZE = "1460x820"
COUNTDOWN_SECONDS = 3
# Cuanto se queda el "YA!" en pantalla antes de dejar la frase despejada.
COUNTDOWN_GO_MS = 400
# Segundos de contrarreloj a partir de los cuales el crono avisa por color.
TIMER_WARN_SECONDS = 10
TIMER_DANGER_SECONDS = 5
# Con el crono recien arrancado el cociente se dispara (una pulsacion en unos
# pocos milisegundos son miles de ppm), asi que el ritmo no se muestra hasta
# tener una medida con sentido.
MIN_PPM_SECONDS = 1.0
# Cuanto se queda en rojo el caracter en el que te has trabado.
ERROR_FLASH_MS = 240
PHRASE_COUNTS = ("1", "3", "5", "10")
DURATIONS = ("30", "60", "120")
PHRASE_PLACEHOLDER = "Aqui aparecera la frase a escribir."
# La cuenta atras cambia de color en cada paso: es lo que la hace visible sin
# tener que mirarla fijamente. Cualquier numero fuera del mapa cae en el gris.
COUNTDOWN_COLORS = {3: theme.TEXT_SOFT, 2: theme.PHRASE_FG, 1: theme.BLUE}


class TypingGameApp(tk.Tk):
    """Aplicacion principal de La Tecla Justa."""

    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_TITLE} v{APP_VERSION}")
        self.geometry(APP_SIZE)
        self.minsize(1300, 740)
        self._set_icon()

        self.history_path = HISTORY_PATH
        self.history_data, self.history_warning = self._load_history()

        self.mode_var = tk.StringVar(value="Frases")
        self.level_var = tk.StringVar(value="Normal")
        self.accents_var = tk.BooleanVar(value=False)
        self.pending_var = tk.BooleanVar(value=False)
        self.phrase_count_var = tk.StringVar(value="3")
        self.duration_var = tk.StringVar(value="60")
        self.timer_var = tk.StringVar(value="Crono: listo")
        self.status_var = tk.StringVar(value="Pulsa 'Iniciar partida' o F5 para comenzar.")
        self.goal_status_var = tk.StringVar(value="")
        self.summary_var = tk.StringVar(value="Sin partidas guardadas todavia.")
        self.clear_button_var = tk.StringVar(value="Limpiar tabla")
        # Partidas ocultas al final de la tabla. La aplicacion NUNCA borra el
        # JSON: `Limpiar tabla` solo despeja lo que se ve, y `history_data`
        # sigue entero para que la siguiente partida se guarde junto al resto.
        # Se cuenta desde el final porque las nuevas entran por el principio,
        # asi que despues de limpiar la tabla vuelve a llenarse sola.
        self.hidden_records = 0

        self.metric_vars = {
            "ppm": tk.StringVar(value="0.0"),
            "precision": tk.StringVar(value="100.0%"),
            "errores": tk.StringVar(value="0"),
            "pulsaciones": tk.StringVar(value="0"),
        }

        self.session_active = False
        self.waiting_first_input = True
        self.started_at = 0.0
        self.finished_at = 0.0
        self.ui_job: str | None = None
        self.countdown_job: str | None = None
        self.countdown_clear_job: str | None = None
        self.flash_job: str | None = None
        self.current_phrase = ""
        self.phrases_done = 0
        self.phrase_target = 1
        # Caracteres entregados de la frase en curso. Antes se contaban leyendo
        # la caja de escritura; sin caja, el contador es el estado.
        self.typed_chars = 0
        # El limite del contrarreloj se fija al arrancar, igual que
        # `phrase_target`: leerlo del desplegable en cada refresco dejaba que
        # cambiarlo a mitad de partida acortara o alargara la que estabas
        # jugando, y la guardaba como buena.
        self.duration_limit = int(self.duration_var.get())
        self.tally = SessionTally()
        self.last_result: SessionResult | None = None
        # Frases ya salidas por bloque, para no repetir ninguna hasta haberlas
        # visto todas. Vienen de `ajustes.json` para que valga entre aperturas.
        settings = read_settings(SETTINGS_PATH)
        self.seen_phrases = seen_from_settings(settings)
        # Frases escritas sin errores con «Solo frases pendientes» activada, por
        # bloque. Con la casilla activada ya no salen. La casilla se fija al
        # arrancar la partida en `pending_session`, como el resto de ajustes.
        self.done_phrases = done_from_settings(settings)
        self.pending_session = False
        self.current_index = -1
        # Bloque que se ha completado entero en la partida en curso, para avisar al final.
        self.completed_block = ""

        self.fonts = theme.build_fonts()
        theme.apply_theme(self, self.fonts)
        self._build_ui()
        self._bind_shortcuts()
        self._render_phrase()
        self._refresh_history_view()
        self._update_mode_state()
        if self.history_warning:
            # Con `after` en vez de aqui mismo: el aviso es modal y la ventana
            # todavia no esta dibujada, asi que saldria sobre un hueco gris.
            self.after(0, self._warn_broken_history)
        if not can_write(APP_DIR):
            self.after(0, self._warn_read_only)

    def _set_icon(self) -> None:
        """Pone el icono del juego en esta ventana y en las que abra."""
        icon = resource_path(ICON_FILE)
        if icon is None:
            return
        try:
            self.iconbitmap(default=str(icon))
        except tk.TclError as exc:
            log_warning("ICONO_NO_CARGADO", exc)

    def _warn_read_only(self) -> None:
        """Avisa de que en esta carpeta no se puede guardar nada."""
        messagebox.showwarning(
            APP_TITLE,
            f"No se puede escribir en la carpeta del juego:\n{APP_DIR}\n\n"
            "Puedes jugar, pero no se guardaran las partidas ni los ajustes. "
            "Muevelo a una carpeta tuya, como Documentos.",
        )

    def _load_history(self) -> tuple[list[dict], str]:
        """Carga el historial y aparta el fichero si no se puede leer.

        Un historial ilegible no puede quedarse donde esta: la primera partida
        que se termine llama a `save_history` con lo unico que hay en memoria y
        se lo lleva por delante. Se renombra a `.bak`, se deja en el log y se
        devuelve el aviso que hay que dar en pantalla, porque el log no lo lee
        nadie mientras juega.
        """
        try:
            return read_history(self.history_path), ""
        except UnreadableHistory as exc:
            backup = quarantine_history(self.history_path)
            log_warning("HISTORIAL_NO_LEIDO", f"{self.history_path} | {exc} | copia={backup or 'no'}")
            if backup is None:
                return [], (
                    "El historial de partidas no se ha podido leer y tampoco se ha podido "
                    f"apartar una copia:\n{self.history_path}\n\n"
                    "El juego arranca sin historial, pero la proxima partida que termines "
                    "va a sobrescribir el fichero. Sacalo de la carpeta si quieres conservarlo."
                )
            return [], (
                "El historial de partidas no se ha podido leer y se empieza de cero.\n\n"
                f"El fichero anterior se ha guardado como:\n{backup.name}\n\n"
                "No se ha borrado nada: puedes abrirlo con un editor de texto para "
                "recuperar lo que hubiera dentro."
            )

    def _warn_broken_history(self) -> None:
        """Avisa en pantalla de que el historial guardado no se pudo leer."""
        messagebox.showwarning(APP_TITLE, self.history_warning)
        self.history_warning = ""

    def report_callback_exception(self, exc_type, exc_value, exc_tb) -> None:
        """Registra los fallos que ocurren dentro de un callback de Tk.

        Tk se los traga y los imprime por consola, que en el `.exe` no existe,
        asi que sin esto un error al teclear o en un `after` no dejaria rastro:
        el `try` del `main.py` solo ve lo que rompe el `mainloop` entero.
        """
        if exc_value is None:
            exc_value = exc_type()
        log_exception("ERROR_EN_INTERFAZ", exc_value.with_traceback(exc_tb))
        messagebox.showerror(APP_TITLE, f"Error inesperado:\n{exc_value}")

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16, style="Root.TFrame")
        root.pack(fill="both", expand=True)
        root.grid_columnconfigure(0, weight=3)
        root.grid_columnconfigure(1, weight=2)
        root.grid_rowconfigure(1, weight=1)

        header = ttk.Frame(root, style="Root.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)

        ttk.Label(header, text=APP_TITLE, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Practica con frases y contrarreloj, revisa tus metricas y guarda el historial local.",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        version_label = ttk.Label(
            header,
            text=f"Version {APP_VERSION}",
            style="Version.TLabel",
            cursor="hand2",
        )
        version_label.grid(row=0, column=1, sticky="e")
        version_label.bind("<Button-1>", lambda _event: self.show_readme())

        left = ttk.Frame(root, padding=14, style="Panel.TFrame")
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.grid_columnconfigure(0, weight=1)
        # Sin caja de escritura debajo, el hueco sobrante es de la frase: la
        # tarjeta que la contiene es la que crece.
        left.grid_rowconfigure(2, weight=1)

        controls = ttk.Frame(left, style="Panel.TFrame")
        controls.grid(row=0, column=0, sticky="ew")
        controls.grid_columnconfigure(1, weight=1)
        controls.grid_columnconfigure(3, weight=1)

        ttk.Label(controls, text="Modo", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.mode_combo = ttk.Combobox(
            controls,
            textvariable=self.mode_var,
            values=("Frases", "Contrarreloj"),
            state="readonly",
            width=16,
        )
        self.mode_combo.grid(row=0, column=1, sticky="ew", padx=(8, 18))
        self.mode_combo.bind("<<ComboboxSelected>>", self._on_mode_change)

        ttk.Label(controls, text="Dificultad", style="Section.TLabel").grid(row=0, column=2, sticky="w")
        self.level_combo = ttk.Combobox(
            controls,
            textvariable=self.level_var,
            values=PHRASE_LEVELS,
            state="readonly",
            width=14,
        )
        self.level_combo.grid(row=0, column=3, sticky="ew", padx=(8, 0))
        self.level_combo.bind("<<ComboboxSelected>>", self._on_phrase_source_change)

        ttk.Label(controls, text="Frases", style="Section.TLabel").grid(
            row=1, column=0, sticky="w", pady=(10, 0)
        )
        self.phrase_count_combo = ttk.Combobox(
            controls,
            textvariable=self.phrase_count_var,
            values=PHRASE_COUNTS,
            state="readonly",
            width=16,
        )
        self.phrase_count_combo.grid(row=1, column=1, sticky="ew", padx=(8, 18), pady=(10, 0))

        ttk.Label(controls, text="Duracion", style="Section.TLabel").grid(
            row=1, column=2, sticky="w", pady=(10, 0)
        )
        self.duration_combo = ttk.Combobox(
            controls,
            textvariable=self.duration_var,
            values=DURATIONS,
            state="readonly",
            width=14,
        )
        self.duration_combo.grid(row=1, column=3, sticky="ew", padx=(8, 0), pady=(10, 0))

        self.accents_check = ttk.Checkbutton(
            controls,
            text="Escribir con tildes",
            variable=self.accents_var,
            style="Panel.TCheckbutton",
            command=self._on_phrase_source_change,
        )
        self.accents_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 0))

        self.pending_check = ttk.Checkbutton(
            controls,
            text="Solo frases pendientes",
            variable=self.pending_var,
            style="Panel.TCheckbutton",
            command=self._on_phrase_source_change,
        )
        self.pending_check.grid(row=2, column=2, columnspan=2, sticky="w", pady=(12, 0))

        buttons = ttk.Frame(left, style="Panel.TFrame")
        buttons.grid(row=1, column=0, sticky="ew", pady=(14, 12))
        buttons.grid_columnconfigure(2, weight=1)

        self.start_button = ttk.Button(buttons, text="Iniciar partida", command=self.start_session)
        self.start_button.grid(row=0, column=0, sticky="w")

        self.finish_button = ttk.Button(
            buttons,
            text="Finalizar",
            style="Secondary.TButton",
            command=self.finish_session,
            state="disabled",
        )
        self.finish_button.grid(row=0, column=1, sticky="w", padx=(8, 0))

        self.timer_label = ttk.Label(buttons, textvariable=self.timer_var, style="Timer.TLabel")
        self.timer_label.grid(row=0, column=2, sticky="e")

        # La frase es la zona de escritura: no hay caja aparte que repita en
        # blanco lo que la frase ya pinta en verde. Se escribe mirando a un
        # unico sitio y el cursor avanza sobre el texto que estas leyendo.
        phrase_card = ttk.Frame(left, padding=12, style="Accent.TFrame")
        phrase_card.grid(row=2, column=0, sticky="nsew")
        phrase_card.grid_columnconfigure(0, weight=1)
        # La frase queda centrada en la tarjeta: el hueco de arriba y el de
        # abajo reparten a partes iguales el espacio que dejo la caja.
        phrase_card.grid_rowconfigure(1, weight=1)
        phrase_card.grid_rowconfigure(3, weight=1)

        ttk.Label(phrase_card, text="Frase actual", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Frame(phrase_card, style="Accent.TFrame").grid(row=1, column=0, sticky="nsew")

        self.phrase_text = tk.Text(
            phrase_card,
            height=3,
            # El ancho declarado es el que reparte los dos paneles, porque es
            # lo mas ancho que pide el de la izquierda. Con las ochenta
            # columnas de serie, a 16 puntos, la frase se comia el ancho de la
            # tabla del historial y le cortaba las ultimas columnas.
            width=56,
            wrap="word",
            bg=theme.PHRASE_BG,
            fg=theme.PHRASE_FG,
            relief="flat",
            padx=12,
            pady=10,
            font=self.fonts["phrase"],
            cursor="arrow",
            highlightthickness=0,
            state="disabled",
        )
        self.phrase_text.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        # El orden importa: la ultima marca configurada tiene prioridad, y el
        # destello de error tiene que ganarle al cursor de posicion.
        self.phrase_text.tag_configure("ok", foreground=theme.OK_GREEN)
        self.phrase_text.tag_configure("pending", foreground=theme.TEXT_MUTED)
        self.phrase_text.tag_configure("cursor", background=theme.CURSOR_BG, underline=True)
        self.phrase_text.tag_configure("bad", foreground=theme.BAD_FG, background=theme.BAD_BG)

        # El teclado lo recoge la frase, que se queda `disabled` y no escribe
        # nada por su cuenta: `_on_key_press` corta todas las pulsaciones y solo
        # avanza la posicion cuando la tecla es la correcta. Asi no hay
        # retroceso, ni flechas, ni forma de descuadrar lo escrito.
        self.phrase_text.bind("<KeyPress>", self._on_key_press)
        self.phrase_text.bind("<Tab>", self._on_skip_phrase)
        # El clic da el foco pero no selecciona ni mueve el cursor: la frase no
        # se puede copiar, que seria la forma mas comoda de hacer trampa.
        for sequence in ("<Button-1>", "<B1-Motion>", "<Double-Button-1>"):
            self.phrase_text.bind(sequence, self._on_phrase_click)
        for sequence in ("<<Copy>>", "<Control-c>", "<Control-C>"):
            self.phrase_text.bind(sequence, self._block_event)

        # Pegar la frase daria un 100% de precision instantaneo. Con las
        # pulsaciones interceptadas no deberia colarse nada, pero `<<Paste>>` no
        # viaja solo por el teclado y dejar el cierre puesto no cuesta nada.
        for sequence in ("<<Paste>>", "<<PasteSelection>>", "<Control-v>", "<Control-V>", "<Shift-Insert>", "<Button-2>"):
            self.phrase_text.bind(sequence, self._block_paste)

        # Debajo de la frase no va nada mas: es el hueco que dejo la caja de
        # escritura y donde sale la cuenta atras, que asi se ve grande sin tapar
        # la frase, que es lo que estas leyendo. Se coloca con `place` al vuelo
        # y se retira sola, asi que no descuadra nada cuando no esta.
        self.countdown_area = ttk.Frame(phrase_card, style="Accent.TFrame")
        self.countdown_area.grid(row=3, column=0, sticky="nsew", pady=(6, 0))

        self.countdown_label = tk.Label(
            self.countdown_area,
            text="",
            bg=theme.PHRASE_BG,
            fg=theme.TEXT,
            font=self.fonts["countdown"],
        )

        status_box = ttk.Frame(left, style="Panel.TFrame")
        status_box.grid(row=3, column=0, sticky="sw", pady=(10, 0))
        ttk.Label(status_box, textvariable=self.status_var, style="Info.TLabel", wraplength=620, justify="left").grid(
            row=0, column=0, sticky="w"
        )
        # El objetivo va en su propia linea y no dentro del estado: una etiqueta
        # tiene un solo color, y cumplido tiene que destacar. Sin objetivo que
        # contar se retira con `grid_remove` para no dejar un hueco en blanco.
        self.goal_label = ttk.Label(status_box, textvariable=self.goal_status_var, style="Info.TLabel")
        self.goal_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.goal_label.grid_remove()

        metrics = ttk.Frame(left, style="Panel.TFrame")
        metrics.grid(row=4, column=0, sticky="ew", pady=(14, 0))
        for column in range(4):
            metrics.grid_columnconfigure(column, weight=1)

        metric_defs = [
            ("ppm", "PPM"),
            ("precision", "Precision"),
            ("errores", "Errores"),
            ("pulsaciones", "Pulsaciones"),
        ]
        for index, (key, title) in enumerate(metric_defs):
            card = ttk.Frame(metrics, padding=10, style="Metric.TFrame")
            card.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0))
            ttk.Label(card, text=title, style="MetricTitle.TLabel").grid(row=0, column=0, sticky="w")
            ttk.Label(card, textvariable=self.metric_vars[key], style="MetricValue.TLabel").grid(
                row=1,
                column=0,
                sticky="w",
                pady=(6, 0),
            )

        right = ttk.Frame(root, padding=14, style="Panel.TFrame")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        ttk.Label(right, text="Historial", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            right,
            text=(
                f"Se ven las {HISTORY_VIEW_LIMIT} ultimas partidas y se guardan {HISTORY_LIMIT}. "
                "Las marcadas con * se cortaron antes de acabar y no cuentan para records ni medias."
            ),
            style="Info.TLabel",
            wraplength=480,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(6, 10))

        history_frame = ttk.Frame(right, style="Accent.TFrame")
        history_frame.grid(row=2, column=0, sticky="nsew")
        history_frame.grid_columnconfigure(0, weight=1)
        history_frame.grid_rowconfigure(0, weight=1)

        columns = ("fecha", "modo", "ppm", "precision", "errores", "frases", "tiempo")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=14)
        self.history_tree.grid(row=0, column=0, sticky="nsew")

        # La fecha lleva dia y hora y es la que manda en el ancho; el resto son
        # numeros cortos y ahi lo que manda es el encabezado, mas largo que el
        # valor. Suman menos que el panel para que quepan sin cortarse.
        headings = [
            ("fecha", 113),
            ("modo", 103),
            ("ppm", 44),
            ("precision", 78),
            ("errores", 66),
            ("frases", 56),
            ("tiempo", 60),
        ]
        for name, width in headings:
            self.history_tree.heading(name, text=name.upper())
            self.history_tree.column(name, width=width, minwidth=50, anchor="center", stretch=True)

        scroll_y = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        scroll_y.grid(row=0, column=1, sticky="ns")
        self.history_tree.configure(yscrollcommand=scroll_y.set)

        footer = ttk.Frame(right, style="Panel.TFrame")
        footer.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        footer.grid_columnconfigure(0, weight=1)

        ttk.Label(footer, textvariable=self.summary_var, style="Info.TLabel", wraplength=360, justify="left").grid(
            row=0,
            column=0,
            sticky="w",
        )
        buttons = ttk.Frame(footer, style="Panel.TFrame")
        buttons.grid(row=1, column=0, sticky="w", pady=(10, 0))
        ttk.Button(buttons, text="Ver progresion", command=self.show_progress).grid(row=0, column=0)
        ttk.Button(buttons, text="Borrar partida", style="Secondary.TButton", command=self.delete_selected_record).grid(
            row=0,
            column=1,
            padx=(10, 0),
        )
        ttk.Button(
            buttons,
            textvariable=self.clear_button_var,
            style="Secondary.TButton",
            command=self.toggle_history_view,
        ).grid(row=0, column=2, padx=(10, 0))

    def show_readme(self) -> None:
        """Abre la descripcion del juego y su historial de versiones."""
        popup = tk.Toplevel(self)
        popup.title(f"{APP_TITLE} {APP_VERSION} - README")
        popup.geometry("820x620")
        popup.minsize(680, 480)
        popup.configure(bg=theme.BACKGROUND)
        popup.transient(self)
        popup.grab_set()

        root = ttk.Frame(popup, padding=14, style="Root.TFrame")
        root.pack(fill="both", expand=True)

        text_area = scrolledtext.ScrolledText(
            root,
            wrap="word",
            bg=theme.INPUT_BG,
            fg=theme.TEXT,
            insertbackground=theme.TEXT,
            selectbackground=theme.BLUE,
            selectforeground="#ffffff",
            relief="flat",
            borderwidth=0,
            padx=16,
            pady=16,
            font=("Consolas", 10),
        )
        text_area.pack(fill="both", expand=True)
        text_area.insert("1.0", read_readme())
        text_area.configure(state="disabled")

        ttk.Button(root, text="Cerrar", command=popup.destroy).pack(anchor="e", pady=(10, 0))

    def _bind_shortcuts(self) -> None:
        self.bind("<F5>", self._on_shortcut_start)
        self.bind("<Escape>", self._on_shortcut_finish)
        # `_on_key_press` corta la propagacion, asi que los atajos se repiten
        # sobre la frase, que es quien tiene el foco mientras juegas. Al ser mas
        # concretos que `<KeyPress>`, Tk les da prioridad.
        self.phrase_text.bind("<F5>", self._on_shortcut_start)
        self.phrase_text.bind("<Escape>", self._on_shortcut_finish)

    def _visible_history(self) -> list[dict]:
        """Partidas que se pintan en la tabla.

        Las ocultas por `Limpiar tabla` son las ultimas de la lista, y las
        nuevas entran por el principio, asi que lo visible es siempre un prefijo
        de `history_data` y el indice de una fila sigue siendo el de la lista.
        El recuento se recorta porque el fichero se queda en `HISTORY_LIMIT` y
        las partidas ocultas pueden haberse caido por abajo desde entonces.
        """
        hidden = min(self.hidden_records, len(self.history_data))
        return self.history_data[: len(self.history_data) - hidden]

    def _refresh_history_view(self) -> None:
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        visible = self._visible_history()
        self.clear_button_var.set("Mostrar historial" if self.hidden_records else "Limpiar tabla")

        if not visible:
            if self.history_data:
                self.summary_var.set(
                    f"Tabla limpiada. El fichero conserva {len(self.history_data)} partidas: "
                    "pulsa 'Mostrar historial' para volver a verlas."
                )
            else:
                self.summary_var.set("Sin partidas guardadas todavia.")
            return

        for item in visible[:HISTORY_VIEW_LIMIT]:
            mark = "" if is_complete(item) else " *"
            self.history_tree.insert(
                "",
                tk.END,
                values=(
                    item.get("timestamp", "-"),
                    mode_label(item),
                    item.get("ppm", "0.0"),
                    item.get("accuracy", "0.0%"),
                    item.get("errors", "0"),
                    # Las partidas guardadas antes de que existiera el campo no
                    # lo traen: un guion, que un 0 se leeria como que no
                    # completaste ninguna.
                    item.get("completed_phrases", "-"),
                    duration_label(item) + mark,
                ),
            )

        best = max(complete_records(self.history_data), key=history_ppm, default=None)
        if best is None:
            resumen = "Todavia no hay ninguna partida completa"
        else:
            resumen = (
                f"Mejor ritmo guardado: {best.get('ppm', '0.0')} ppm en modo {mode_label(best)} "
                f"el {best.get('timestamp', '-')}"
            )
        # La tabla ensena veinte filas como mucho, pero el fichero guarda hasta
        # `HISTORY_LIMIT`: sin esta coletilla pareceria que lo demas se ha
        # perdido, cuando es justo lo que alimenta la ventana de progresion.
        if len(self.history_data) > HISTORY_VIEW_LIMIT:
            resumen += f" ({len(self.history_data)} partidas guardadas, se listan las {HISTORY_VIEW_LIMIT} ultimas)"
        self.summary_var.set(resumen)

    def _on_mode_change(self, _event: tk.Event | None = None) -> None:
        self._update_mode_state()

    def _on_phrase_source_change(self, _event: tk.Event | None = None) -> None:
        """Refresca la frase de muestra al cambiar de nivel o de tildes."""
        if self.session_active:
            return
        self.current_phrase = ""
        self._render_phrase()

    def _update_mode_state(self) -> None:
        """Deja activo solo el ajuste que usa el modo elegido, y ninguno jugando.

        Con la partida en marcha se apagan los dos: el numero de frases y la
        duracion se fijan al arrancar, asi que dejar uno activo invitaria a
        cambiar a mitad de partida algo que ya no manda sobre ella. Se llama
        tambien desde `start_session` y `finish_session`, y por eso sale sin
        tocar los textos si hay partida: el crono y el estado los lleva ella.
        """
        frases = self.mode_var.get() == "Frases"
        self.phrase_count_combo.state(["!disabled" if frases and not self.session_active else "disabled"])
        self.duration_combo.state(["!disabled" if not frases and not self.session_active else "disabled"])
        if self.session_active:
            return

        # La linea del objetivo es de la partida terminada: al cambiar de modo
        # deja de venir a cuento. `finish_session` la pone despues de llamar aqui.
        self._show_goal_status("")
        if frases:
            self.timer_var.set("Crono: listo")
            self.status_var.set(
                "Modo frases: la tecla equivocada no escribe, se apunta como error. Tab salta la frase."
            )
        else:
            self.status_var.set(
                "Modo contrarreloj: frases seguidas hasta que se acabe el tiempo. Tab salta la frase."
            )

    def _block_event(self, _event: tk.Event) -> str:
        return "break"

    def _block_paste(self, _event: tk.Event) -> str:
        self.status_var.set("Pegar esta desactivado: la frase hay que escribirla.")
        return "break"

    def _on_phrase_click(self, _event: tk.Event) -> str:
        """Da el foco a la frase sin dejar que se seleccione ni se copie."""
        self.phrase_text.focus_set()
        return "break"

    def _on_shortcut_start(self, _event: tk.Event) -> str:
        if str(self.start_button["state"]) != "disabled":
            self.start_session()
        return "break"

    def _on_shortcut_finish(self, _event: tk.Event) -> str:
        self.finish_session()
        return "break"

    def start_session(self) -> None:
        self._cancel_jobs()
        self._hide_countdown()
        self._set_timer_style("Timer.TLabel")

        self.session_active = True
        self.waiting_first_input = True
        self.started_at = 0.0
        self.finished_at = 0.0
        self.phrases_done = 0
        self.phrase_target = int(self.phrase_count_var.get()) if self.mode_var.get() == "Frases" else 0
        # El limite del contrarreloj se fija aqui, igual que las frases: a
        # partir de ahora el desplegable queda apagado y no manda sobre el crono.
        self.duration_limit = int(self.duration_var.get())
        self.typed_chars = 0
        self.tally = SessionTally()
        self.last_result = None
        self.current_phrase = ""
        self.pending_session = self.pending_var.get()
        self.completed_block = ""

        self._set_new_phrase()
        self._render_phrase()
        self._reset_metrics()

        self.start_button.configure(state="disabled")
        self.finish_button.configure(state="normal")
        self.mode_combo.state(["disabled"])
        self.level_combo.state(["disabled"])
        self.accents_check.state(["disabled"])
        self.pending_check.state(["disabled"])
        self._update_mode_state()

        self._show_goal_status("")
        self.status_var.set("Preparate: la frase ya esta en pantalla.")
        self._run_countdown(COUNTDOWN_SECONDS)

    def _run_countdown(self, remaining: int) -> None:
        if not self.session_active:
            return

        if remaining > 0:
            self._show_countdown(str(remaining), COUNTDOWN_COLORS.get(remaining, theme.TEXT_SOFT))
            self.timer_var.set(f"Empieza en {remaining}...")
            self.countdown_job = self.after(1000, self._run_countdown, remaining - 1)
            return

        self.countdown_job = None
        self._show_countdown("YA!", theme.OK_GREEN)
        self.countdown_clear_job = self.after(COUNTDOWN_GO_MS, self._hide_countdown)
        self.phrase_text.focus_set()

        if self.mode_var.get() == "Contrarreloj":
            self.timer_var.set(f"Tiempo: {self.duration_limit} s")
            self.status_var.set("Ya! El tiempo empieza con tu primera pulsacion.")
        else:
            self.timer_var.set("Crono: esperando primera tecla")
            self.status_var.set(f"Ya! Frase 1 de {self.phrase_target}.")

    def _show_countdown(self, text: str, color: str) -> None:
        """Saca el numero de la cuenta atras en el hueco de debajo de la frase."""
        self.countdown_label.configure(text=text, fg=color)
        self.countdown_label.place(relx=0.5, rely=0.5, anchor="center")

    def _hide_countdown(self) -> None:
        """Retira la cuenta atras. Se llama tambien al cancelar la partida."""
        self.countdown_clear_job = None
        self.countdown_label.place_forget()

    def _set_timer_style(self, style_name: str) -> None:
        if str(self.timer_label["style"]) != style_name:
            self.timer_label.configure(style=style_name)

    def _cancel_jobs(self) -> None:
        for attribute in ("ui_job", "countdown_job", "countdown_clear_job", "flash_job"):
            job = getattr(self, attribute)
            if job is not None:
                self.after_cancel(job)
                setattr(self, attribute, None)

    def finish_session(self, reached_end: bool = False) -> None:
        """Termina la partida. `reached_end` solo si ha llegado a su final.

        Escape y el boton `Finalizar` la cortan antes, y entonces se guarda como
        incompleta: no cuenta para records ni medias.
        """
        if not self.session_active:
            return

        self.session_active = False
        self.finish_button.configure(state="disabled")
        self.start_button.configure(state="normal")
        self.mode_combo.state(["!disabled"])
        self.level_combo.state(["!disabled"])
        self.accents_check.state(["!disabled"])
        self.pending_check.state(["!disabled"])
        # Devuelve al ajuste del modo activo el estado que le toca. Va antes de
        # los textos del resultado porque tambien escribe el suyo.
        self._update_mode_state()
        self._cancel_jobs()
        # `_cancel_jobs` para el temporizador que lo retira, pero si la partida
        # se cancela con Escape durante la cuenta atras el numero sigue puesto.
        self._hide_countdown()
        self._set_timer_style("Timer.TLabel")
        self.phrase_text.tag_remove("bad", "1.0", tk.END)
        # Tambien si se cancela: las frases que se han visto ya cuentan como salidas.
        self._save_seen_phrases()

        if self.started_at == 0.0:
            self.timer_var.set("Crono: sin iniciar")
            self.status_var.set("La partida se ha cancelado antes de empezar a escribir.")
            self._update_metrics_preview()
            return

        self.finished_at = time.perf_counter()
        result = self._build_result(reached_end)
        self.last_result = result
        # La mejor marca se busca antes de guardar: despues, la partida nueva
        # estaria en la lista y se compararia consigo misma.
        best = previous_best(self.history_data, result.mode, result.level, result.accents)
        self._persist_result(result)
        # Se lee en cada partida y no al arrancar: el objetivo se fija desde la
        # ventana de progresion y tiene que valer sin reabrir el juego.
        goal = goal_from_settings(read_settings(SETTINGS_PATH))

        self.timer_var.set(f"Tiempo final: {result.duration_seconds:.1f} s")
        self.status_var.set(self._result_message(result, best))
        if goal is not None and result.completed:
            record = record_from_result(result)
            self._show_goal_status(self._goal_message(record, goal), meets_goal(record, goal.ppm, goal.accuracy))
        self._update_metrics_from_result(result)
        self._log_result(result)
        self._announce_completed_block()

    def _pending_message(self) -> str:
        """Cuantas frases van completadas en el bloque elegido, para el estado."""
        level = self.level_var.get()
        accents = self.accents_var.get()
        pool = phrases_for(level, accents)
        done = done_count(self.done_phrases.get(deck_key(level, phrase_variant(accents)), frozenset()), len(pool))
        variante = "con tildes" if accents else "sin tildes"
        return f"Completadas en {level} {variante}: {done}/{len(pool)}."

    def _announce_completed_block(self) -> None:
        """Avisa de que se ha completado un bloque entero. Ya se ha reiniciado."""
        if not self.completed_block:
            return
        bloque, self.completed_block = self.completed_block, ""
        messagebox.showinfo(
            APP_TITLE,
            f"Has completado todas las frases de {bloque} sin errores.\n\n"
            "El bloque vuelve a empezar: todas sus frases cuentan otra vez como pendientes.",
        )

    def _show_goal_status(self, text: str, met: bool = False) -> None:
        """Pone la linea del objetivo, en ambar si se ha cumplido. Vacia la retira."""
        self.goal_status_var.set(text)
        if not text:
            self.goal_label.grid_remove()
            return
        self.goal_label.configure(style="GoalMet.TLabel" if met else "Info.TLabel")
        self.goal_label.grid()

    def _result_message(self, result: SessionResult, best: float | None) -> str:
        """Resumen de la partida, con el record y las teclas falladas si los hay."""
        parts = [
            f"{'Partida finalizada' if result.completed else 'Partida incompleta, no cuenta para records ni medias'}. "
            f"{result.ppm:.1f} ppm, {result.accuracy:.1f}% de precision, "
            f"{result.errors} errores en {result.keystrokes} pulsaciones y "
            f"{result.completed_phrases} frases completas."
        ]
        if self.pending_session:
            parts.append(self._pending_message())
        if result.completed and best is not None and result.ppm > best:
            variante = "con tildes" if result.accents else "sin tildes"
            parts.append(
                f"Nuevo record en {result.mode} {result.level} {variante} (antes {best:.1f} ppm)."
            )

        missed = most_missed(key_totals([record_from_result(result)]))
        if missed:
            teclas = ", ".join(f"{key_label(item.key)} ({item.misses} de {item.presses})" for item in missed)
            parts.append(f"Teclas mas falladas: {teclas}.")
        return " ".join(parts)

    @staticmethod
    def _goal_message(record: dict, goal: Goal) -> str:
        """Si la partida cumple el objetivo y, si no, que le ha faltado."""
        goal_text = f"{goal.ppm:g} ppm con {goal.accuracy:g}%"
        if meets_goal(record, goal.ppm, goal.accuracy):
            return f"Objetivo cumplido ({goal_text})."
        lacking = []
        if history_ppm(record) < goal.ppm:
            lacking.append("ritmo")
        if record_accuracy(record) < goal.accuracy:
            lacking.append("precision")
        return f"Objetivo sin cumplir ({goal_text}): falta {' y '.join(lacking)}."

    def _log_result(self, result: SessionResult) -> None:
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

    def delete_selected_record(self) -> None:
        """Borra del historial la partida marcada en la tabla.

        La fila se localiza por su posicion, no por lo que muestra: dos partidas
        pueden coincidir en todas las columnas y el `timestamp` solo baja al
        minuto. `_refresh_history_view` pinta las filas en el orden de
        `history_data`, asi que el indice de la tabla es el de la lista.
        """
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showinfo(APP_TITLE, "Marca en la tabla la partida que quieres borrar.")
            return

        index = self.history_tree.index(selection[0])
        if index >= len(self._visible_history()):
            return

        record = self.history_data[index]
        confirm = messagebox.askyesno(
            APP_TITLE,
            f"Quieres borrar la partida de {record.get('timestamp', '-')} "
            f"en modo {mode_label(record)}?",
        )
        if not confirm:
            return

        removed = self.history_data.pop(index)
        try:
            save_history(self.history_path, self.history_data)
        except OSError as exc:
            # Si no se puede escribir, el fichero sigue teniendo la partida: se
            # devuelve a la lista para que la tabla no mienta sobre lo guardado.
            self.history_data.insert(index, removed)
            log_exception("ERROR_BORRANDO_PARTIDA", exc)
            messagebox.showerror(APP_TITLE, f"No se pudo borrar la partida:\n{exc}")
            return

        log_event("PARTIDA_BORRADA", fecha=removed.get("timestamp", "-"))
        self._refresh_history_view()

    def toggle_history_view(self) -> None:
        """Despeja la tabla del historial, o la vuelve a llenar.

        **No borra nada.** El fichero de partidas no lo toca la aplicacion: si
        alguna vez hay que vaciarlo de verdad, se borra el JSON a mano. Aqui
        solo se decide que se ve, asi que lo oculto vuelve al pulsar otra vez,
        al terminar la siguiente partida o al reabrir el juego.
        """
        if self.hidden_records:
            self.hidden_records = 0
            self._refresh_history_view()
            return

        if not self.history_data:
            messagebox.showinfo(APP_TITLE, "No hay partidas en la tabla.")
            return

        # El aviso sigue estando aunque no se pierda nada: el boton esta al lado
        # de `Borrar partida` y conviene dejar claro cual de los dos es cual.
        confirm = messagebox.askyesno(
            APP_TITLE,
            f"Quitar de la tabla las {len(self._visible_history())} partidas que se ven?\n\n"
            "No se borra nada: el fichero del historial se queda como esta y "
            "puedes volver a mostrarlo con el mismo boton.",
            icon=messagebox.QUESTION,
        )
        if not confirm:
            return

        self.hidden_records = len(self.history_data)
        log_event("TABLA_HISTORIAL_LIMPIADA", partidas=self.hidden_records)
        self._refresh_history_view()

    def show_progress(self) -> None:
        """Abre la ventana con la evolucion del historial guardado."""
        records = complete_records(self.history_data)
        if not records:
            messagebox.showinfo(APP_TITLE, "Todavia no hay partidas completas de las que ver la progresion.")
            return

        # Se le pasa el historial entero, no lo que ensena la tabla: el sentido
        # de la ventana es mirar mas atras de las veinte ultimas partidas. Las
        # cortadas a medias se quedan fuera: falsearian las medias y la linea.
        ProgressWindow(self, records, SETTINGS_PATH)

    def _set_new_phrase(self) -> None:
        """Saca la siguiente frase del bloque sin repetir ninguna de esta vuelta."""
        level = self.level_var.get()
        accents = self.accents_var.get()
        pool = phrases_for(level, accents)
        key = deck_key(level, phrase_variant(accents))
        exclude = self.done_phrases.get(key, frozenset()) if self.pending_session else frozenset()
        index, self.seen_phrases[key] = pick_phrase(
            pool, self.seen_phrases.get(key, frozenset()), self.current_phrase, exclude=exclude
        )
        self.current_index = index
        self.current_phrase = pool[index]
        self.tally.start_phrase()

    def _mark_phrase_done(self) -> None:
        """Apunta como completada la frase recien terminada sin ningun error."""
        level = self.level_var.get()
        accents = self.accents_var.get()
        pool = phrases_for(level, accents)
        key = deck_key(level, phrase_variant(accents))
        self.done_phrases[key], finished = mark_done(
            self.done_phrases.get(key, frozenset()), self.current_index, len(pool)
        )
        if finished:
            variante = "con tildes" if accents else "sin tildes"
            self.completed_block = f"{level} {variante}"
            log_event("BLOQUE_COMPLETADO", nivel=level, tildes="si" if accents else "no")

    def _save_seen_phrases(self) -> None:
        """Guarda en `ajustes.json` las frases que ya han salido.

        Se llama al terminar la partida y no con cada frase, que seria escribir
        en disco mientras tecleas. Se relee el fichero antes para no pisar el
        objetivo. Si falla solo se apunta: lo peor es alguna frase repetida.
        """
        try:
            settings = with_seen(read_settings(SETTINGS_PATH), self.seen_phrases)
            save_settings(SETTINGS_PATH, with_done(settings, self.done_phrases))
        except OSError as exc:
            log_exception("ERROR_GUARDANDO_FRASES_VISTAS", exc)

    def _render_phrase(self) -> None:
        """Pinta la frase: verde lo entregado, gris lo pendiente, cursor en medio.

        No compara nada porque no hace falta: lo tecleado es siempre un prefijo
        correcto de la frase, asi que la posicion es todo lo que se necesita.
        """
        phrase = self.current_phrase or PHRASE_PLACEHOLDER

        self.phrase_text.configure(state="normal")
        self.phrase_text.delete("1.0", tk.END)
        self.phrase_text.insert("1.0", phrase)
        self.phrase_text.configure(state="disabled")

        if not self.current_phrase:
            self.phrase_text.tag_add("pending", "1.0", tk.END)
            return

        position = self._typed_length()
        if position:
            self.phrase_text.tag_add("ok", "1.0", f"1.0+{position}c")
        if position < len(phrase):
            self.phrase_text.tag_add("pending", f"1.0+{position}c", f"1.0+{len(phrase)}c")
            self.phrase_text.tag_add("cursor", f"1.0+{position}c", f"1.0+{position + 1}c")

    def _flash_error(self, position: int) -> None:
        """Marca en rojo un instante el caracter en el que te has trabado."""
        if position >= len(self.current_phrase):
            return

        if self.flash_job is not None:
            self.after_cancel(self.flash_job)
        self.phrase_text.tag_add("bad", f"1.0+{position}c", f"1.0+{position + 1}c")
        self.flash_job = self.after(ERROR_FLASH_MS, self._clear_flash)

    def _clear_flash(self) -> None:
        self.flash_job = None
        self.phrase_text.tag_remove("bad", "1.0", tk.END)

    def _start_timer_if_needed(self) -> None:
        if not self.session_active or not self.waiting_first_input:
            return

        self.waiting_first_input = False
        self.started_at = time.perf_counter()
        self._schedule_ui_refresh()

    def _schedule_ui_refresh(self) -> None:
        if not self.session_active or self.started_at == 0.0:
            return

        elapsed = time.perf_counter() - self.started_at
        if self.mode_var.get() == "Contrarreloj":
            remaining = max(0.0, self.duration_limit - elapsed)
            self.timer_var.set(f"Tiempo: {remaining:0.1f} s")
            if remaining <= TIMER_DANGER_SECONDS:
                self._set_timer_style("TimerDanger.TLabel")
            elif remaining <= TIMER_WARN_SECONDS:
                self._set_timer_style("TimerWarn.TLabel")
            else:
                self._set_timer_style("Timer.TLabel")
            if remaining <= 0:
                self.ui_job = None
                self.finish_session(reached_end=True)
                return
        else:
            self.timer_var.set(f"Crono: {elapsed:0.1f} s")

        self._update_metrics_preview()
        self.ui_job = self.after(100, self._schedule_ui_refresh)

    def _on_key_press(self, event: tk.Event) -> str:
        """Resuelve una pulsacion: solo la tecla correcta escribe y avanza."""
        if not self.session_active or self.countdown_job is not None:
            return "break"
        if not is_typing_char(event.char):
            return "break"

        self._start_timer_if_needed()

        position = self._typed_length()
        if self.tally.register(self.current_phrase, position, event.char):
            # La tecla acertada no escribe en ningun sitio: adelanta la posicion
            # y del resto se encarga el repintado de la frase, con un caracter
            # mas en verde y el cursor una casilla mas alla.
            self.typed_chars = position + 1
            if self.typed_chars >= len(self.current_phrase):
                self._advance_phrase(completed=True)
            else:
                self._render_phrase()
        else:
            self._flash_error(position)

        self._update_metrics_preview()
        return "break"

    def _on_skip_phrase(self, _event: tk.Event | None = None) -> str:
        """Salta la frase actual sin darla por completada."""
        if not self.session_active or self.countdown_job is not None:
            return "break"

        self._advance_phrase(completed=False)
        return "break"

    def _advance_phrase(self, completed: bool) -> None:
        """Cierra la frase actual y prepara la siguiente, o termina la partida."""
        if completed:
            self.tally.completed_phrases += 1
            if self.pending_session and self.tally.phrase_errors == 0:
                self._mark_phrase_done()
        self.phrases_done += 1

        if self.flash_job is not None:
            self.after_cancel(self.flash_job)
            self._clear_flash()

        self.typed_chars = 0

        if self.mode_var.get() == "Frases" and self.phrases_done >= self.phrase_target:
            self.finish_session(reached_end=True)
            return

        self._set_new_phrase()
        self._render_phrase()
        if self.mode_var.get() == "Frases":
            status = f"Frase {self.phrases_done + 1} de {self.phrase_target}."
        else:
            status = f"Frases completadas: {self.tally.completed_phrases}."
        if self.pending_session:
            status = f"{status} {self._pending_message()}"
        self.status_var.set(status)

    def _reset_metrics(self) -> None:
        self.metric_vars["ppm"].set("0.0")
        self.metric_vars["precision"].set("100.0%")
        self.metric_vars["errores"].set("0")
        self.metric_vars["pulsaciones"].set("0")

    def _typed_length(self) -> int:
        """Caracteres entregados de la frase en curso."""
        return self.typed_chars

    def _elapsed_seconds_for_preview(self) -> float:
        if self.started_at == 0.0:
            return 0.0

        if self.session_active:
            return max(0.0, time.perf_counter() - self.started_at)

        if self.finished_at > 0.0:
            return max(0.0, self.finished_at - self.started_at)

        return 0.0

    def _update_metrics_preview(self) -> None:
        correct_chars = self.tally.correct_chars
        elapsed = self._elapsed_seconds_for_preview()
        ppm = words_per_minute(correct_chars, elapsed) if elapsed >= MIN_PPM_SECONDS else 0.0

        self.metric_vars["ppm"].set(f"{ppm:.1f}")
        self.metric_vars["precision"].set(f"{accuracy_percent(self.tally.keystrokes, correct_chars):.1f}%")
        self.metric_vars["errores"].set(str(self.tally.errors))
        self.metric_vars["pulsaciones"].set(str(self.tally.keystrokes))

    def _build_result(self, reached_end: bool) -> SessionResult:
        elapsed = max(0.1, self.finished_at - self.started_at)
        correct_chars = self.tally.correct_chars

        return SessionResult(
            mode=self.mode_var.get(),
            level=self.level_var.get(),
            accents=self.accents_var.get(),
            duration_seconds=elapsed,
            keystrokes=self.tally.keystrokes,
            correct_chars=correct_chars,
            errors=self.tally.errors,
            accuracy=accuracy_percent(self.tally.keystrokes, correct_chars),
            ppm=words_per_minute(correct_chars, elapsed),
            completed_phrases=self.tally.completed_phrases,
            timestamp=time.strftime("%d-%m-%Y %H:%M"),
            key_presses=dict(self.tally.key_presses),
            key_misses=dict(self.tally.key_misses),
            completed=session_is_complete(
                reached_end,
                self.tally.completed_phrases,
                timed=self.mode_var.get() == "Contrarreloj",
            ),
        )

    def _update_metrics_from_result(self, result: SessionResult) -> None:
        self.metric_vars["ppm"].set(f"{result.ppm:.1f}")
        self.metric_vars["precision"].set(f"{result.accuracy:.1f}%")
        self.metric_vars["errores"].set(str(result.errors))
        self.metric_vars["pulsaciones"].set(str(result.keystrokes))

    def _persist_result(self, result: SessionResult) -> None:
        # Una partida recien jugada se ve siempre: dejarla oculta detras de un
        # `Limpiar tabla` de hace un rato pareceria que no se ha guardado.
        self.hidden_records = 0
        self.history_data.insert(0, record_from_result(result))
        self.history_data = trim_history(self.history_data)
        try:
            save_history(self.history_path, self.history_data)
        except OSError as exc:
            log_exception("ERROR_GUARDANDO_HISTORIAL", exc)
            messagebox.showwarning(APP_TITLE, f"No se pudo guardar el historial:\n{exc}")
        self._refresh_history_view()
