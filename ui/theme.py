"""Tipografias y estilos ttk de la aplicacion."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ui.ventana import px

# Paleta. Los widgets clasicos (`tk.Text`, listas de los desplegables) no pasan
# por ttk y se pintan a mano con estos mismos colores.
BACKGROUND = "#0f1720"
PANEL = "#16212b"
ACCENT = "#1c2b37"
FIELD = "#243746"
BORDER = "#31485c"
TEXT = "#f8fafc"
TEXT_SOFT = "#a7b7c8"
TEXT_MUTED = "#8fa3b5"
BLUE = "#2a7fff"
PHRASE_BG = "#1c2b37"
PHRASE_FG = "#fef3c7"
INPUT_BG = "#0d141b"
OK_GREEN = "#4ade80"
CURSOR_BG = "#33566f"
BAD_BG = "#b91c3c"
BAD_FG = "#fee2e2"
# Cuenta atras y crono: ambar cuando el tiempo aprieta, rojo cuando se acaba.
WARN = "#fbbf24"
DANGER = "#f87171"


def build_fonts() -> dict[str, tkfont.Font]:
    """Prepara las tipografias y ajusta las de por defecto de Tk."""
    fonts = {
        "default": tkfont.nametofont("TkDefaultFont"),
        "text": tkfont.nametofont("TkTextFont"),
        "fixed": tkfont.nametofont("TkFixedFont"),
        "title": tkfont.Font(family="Segoe UI", size=20, weight="bold"),
        "subtitle": tkfont.Font(family="Segoe UI", size=10),
        "section": tkfont.Font(family="Segoe UI", size=12, weight="bold"),
        "metric_value": tkfont.Font(family="Segoe UI", size=18, weight="bold"),
        # La frase es ahora lo unico que se lee mientras juegas: sin caja de
        # escritura debajo repitiendola, se puede pintar mas grande.
        "phrase": tkfont.Font(family="Consolas", size=16),
        "timer": tkfont.Font(family="Segoe UI", size=15, weight="bold"),
        # Las cabeceras de la tabla van por debajo de `section`: con seis
        # columnas en el panel, a 12 puntos «PRECISIÓN» no cabe y sale cortada.
        "heading": tkfont.Font(family="Segoe UI", size=10, weight="bold"),
        "countdown": tkfont.Font(family="Segoe UI", size=64, weight="bold"),
    }
    fonts["default"].configure(family="Segoe UI", size=10)
    fonts["text"].configure(family="Segoe UI", size=10)
    fonts["fixed"].configure(family="Consolas", size=13)
    return fonts


def apply_theme(root: tk.Tk, fonts: dict[str, tkfont.Font]) -> None:
    """Aplica el tema oscuro a la ventana y a todos los widgets ttk."""
    root.configure(bg=BACKGROUND)

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Root.TFrame", background=BACKGROUND)
    style.configure("Panel.TFrame", background=PANEL, relief="flat")
    style.configure("Accent.TFrame", background=ACCENT, relief="flat")
    style.configure(
        "Title.TLabel",
        background=BACKGROUND,
        foreground=TEXT,
        font=fonts["title"],
    )
    style.configure(
        "Subtitle.TLabel",
        background=BACKGROUND,
        foreground=TEXT_SOFT,
        font=fonts["subtitle"],
    )
    style.configure(
        "Version.TLabel",
        background=BACKGROUND,
        foreground="#7dd3fc",
        font=fonts["subtitle"],
    )
    # Apagada mientras se juega: el mismo gris que el texto de un desplegable apagado.
    # El fondo se repite porque clam pone el suyo, gris claro, a lo apagado.
    style.map(
        "Version.TLabel",
        background=[("disabled", BACKGROUND)],
        foreground=[("disabled", "#6b798a")],
    )
    style.configure(
        "Section.TLabel",
        background=PANEL,
        foreground=TEXT,
        font=fonts["section"],
    )
    # La misma letra sobre la tarjeta de la frase, que tiene otro fondo.
    style.configure(
        "AccentSection.TLabel",
        background=ACCENT,
        foreground=TEXT,
        font=fonts["section"],
    )
    style.configure(
        "Info.TLabel",
        background=PANEL,
        foreground="#c3d0dc",
        font=fonts["subtitle"],
    )
    # El crono es el numero que se mira de reojo mientras escribes, asi que va
    # con su propia tipografia y cambia de color segun aprieta el tiempo.
    style.configure(
        "Timer.TLabel",
        background=PANEL,
        foreground=TEXT,
        font=fonts["timer"],
    )
    style.configure("TimerWarn.TLabel", background=PANEL, foreground=WARN, font=fonts["timer"])
    style.configure("TimerDanger.TLabel", background=PANEL, foreground=DANGER, font=fonts["timer"])
    # El objetivo cumplido, debajo del resumen de la partida: en ambar y en
    # negrita para que no se pierda entre el resto del texto de estado.
    style.configure("GoalMet.TLabel", background=PANEL, foreground=WARN, font=fonts["heading"])
    style.configure("Metric.TFrame", background=ACCENT, relief="flat")
    style.configure(
        "MetricTitle.TLabel",
        background=ACCENT,
        foreground=TEXT_SOFT,
        font=fonts["subtitle"],
    )
    style.configure(
        "MetricValue.TLabel",
        background=ACCENT,
        foreground="#ffffff",
        font=fonts["metric_value"],
    )
    style.configure(
        "TButton",
        padding=px(12, 7),
        background=BLUE,
        foreground="#ffffff",
        borderwidth=0,
    )
    style.map(
        "TButton",
        background=[("active", "#4b93ff"), ("disabled", "#5f6b77")],
        foreground=[("disabled", "#d6d9de")],
    )
    style.configure("Secondary.TButton", background="#324554", foreground=TEXT)
    style.map(
        "Secondary.TButton",
        background=[("active", "#41586a"), ("disabled", "#5f6b77")],
    )
    style.configure(
        "TCombobox",
        fieldbackground=FIELD,
        background=FIELD,
        foreground=TEXT,
        arrowcolor=TEXT,
        bordercolor=BORDER,
        lightcolor=FIELD,
        darkcolor=FIELD,
        borderwidth=0,
        arrowsize=px(12),
        padding=px(5),
    )
    # Los desplegables son `readonly`, y en clam ese estado trae su propio gris
    # claro (#dcdad5) que se salta el `configure` de arriba: el texto claro sobre
    # ese fondo era lo que no se leia. Hay que darle el color estado por estado,
    # incluidos los bordes, que si no quedan blancos.
    #
    # `disabled` va SIEMPRE delante de `readonly`: un desplegable apagado tiene
    # los dos estados a la vez y ttk se queda con la primera regla que encaja,
    # asi que al reves se veria igual que uno activo.
    style.map(
        "TCombobox",
        fieldbackground=[("disabled", "#1b2733"), ("readonly", FIELD)],
        background=[("disabled", "#1b2733"), ("readonly", FIELD)],
        foreground=[("disabled", "#6b798a"), ("readonly", TEXT)],
        arrowcolor=[("disabled", "#6b798a"), ("readonly", TEXT)],
        bordercolor=[("disabled", "#26333f"), ("readonly", BORDER)],
        lightcolor=[("disabled", "#1b2733"), ("readonly", FIELD)],
        darkcolor=[("disabled", "#1b2733"), ("readonly", FIELD)],
        selectbackground=[("disabled", "#1b2733"), ("readonly", FIELD)],
        selectforeground=[("disabled", "#6b798a"), ("readonly", TEXT)],
    )
    # Las casillas del objetivo, en la ventana de progresion. Son editables, asi
    # que no tienen el problema del `readonly` de los desplegables, pero clam
    # las pinta blancas y con el cursor negro si no se les da todo esto.
    style.configure(
        "TSpinbox",
        fieldbackground=FIELD,
        background=FIELD,
        foreground=TEXT,
        insertcolor=TEXT,
        arrowcolor=TEXT,
        bordercolor=BORDER,
        lightcolor=FIELD,
        darkcolor=FIELD,
        selectbackground=BLUE,
        selectforeground="#ffffff",
        arrowsize=px(10),
        padding=px(4),
    )
    style.configure("TScrollbar", arrowsize=px(14))
    # La lista desplegable es un Listbox clasico, fuera del alcance de ttk.
    root.option_add("*TCombobox*Listbox.background", ACCENT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", BLUE)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

    style.configure(
        "Panel.TCheckbutton",
        background=PANEL,
        foreground=TEXT,
        font=fonts["section"],
        indicatorbackground=FIELD,
        indicatorforeground="#ffffff",
        indicatorsize=px(13),
        upperbordercolor=BORDER,
        lowerbordercolor=BORDER,
        focuscolor=PANEL,
        padding=px(0, 2),
    )
    style.map(
        "Panel.TCheckbutton",
        background=[("active", PANEL)],
        foreground=[("disabled", "#7c8b9a")],
        indicatorbackground=[
            ("disabled", "#1b2733"),
            ("selected", BLUE),
            ("!selected", FIELD),
        ],
        indicatorforeground=[("selected", "#ffffff")],
        upperbordercolor=[("disabled", "#26333f"), ("selected", BLUE)],
        lowerbordercolor=[("disabled", "#26333f"), ("selected", BLUE)],
    )
    style.configure(
        "Treeview",
        background="#101820",
        fieldbackground="#101820",
        foreground="#e6edf3",
        rowheight=px(28),
        borderwidth=0,
    )
    style.map("Treeview", background=[("selected", BLUE)])
    style.configure(
        "Treeview.Heading",
        background=FIELD,
        foreground=TEXT,
        font=fonts["heading"],
        relief="flat",
    )
