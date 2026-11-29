"""Escalado de Windows y tamano de las ventanas.

Sin declararse compatible con el escalado, Windows dibuja la ventana a 96 ppp y
la estira como una foto: en un portatil al 125 o al 150 % todo se ve borroso.
Declararse compatible lo arregla, pero a cambio los pixeles pasan a ser de
verdad: los tipos de letra van en puntos y Tk los escala solo, y todo lo que se
mide en pixeles (margenes, columnas, tamano de la ventana) hay que multiplicarlo
a mano. Eso es `px`, y **cualquier medida nueva de la interfaz pasa por ahi**.
"""

from __future__ import annotations

import ctypes
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk

# Puntos por pulgada de una pantalla al 100 %.
BASE_DPI = 96
# Lo que ocupan el borde y la barra de titulo, que `geometry` no cuenta.
FRAME_WIDTH = 18
FRAME_HEIGHT = 42
# Lo que necesita la ventana que mas pide, al 100 %. Es lo que queda libre en una
# pantalla de 1280x720 quitando la barra de tareas y el marco.
NEEDED_SIZE = (1240, 620)
# Por debajo de esto la letra ya no se lee: mejor que se corte algo.
MIN_SCALE = 0.7
SPI_GETWORKAREA = 0x0030
PROCESS_SYSTEM_DPI_AWARE = 1

# La escala de Windows y la que se usa, que es menor si con aquella no se cabe.
_system_scale = 1.0
_scale = 1.0


def enable_dpi_awareness() -> None:
    """Pide a Windows que no estire la ventana. Va antes de crear la de Tk.

    Compatible con el ppp del sistema y no con el de cada monitor: Tk 8.6 no
    rehace sus medidas cuando una ventana cambia de pantalla.
    """
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(PROCESS_SYSTEM_DPI_AWARE)
    except (AttributeError, OSError):
        pass


def fit_scale(system_scale: float, available: tuple[int, int]) -> float:
    """Escala con la que todo cabe en la pantalla, sin pasar de la de Windows."""
    largest = min(available[0] / NEEDED_SIZE[0], available[1] / NEEDED_SIZE[1])
    return max(MIN_SCALE, min(system_scale, largest))


def load_scale(root: tk.Tk) -> None:
    """Elige la escala de la interfaz. Se llama antes de construirla.

    Es la de Windows, salvo que con ella no se quepa: en una pantalla pequena se
    reduce todo por igual, letra incluida, en vez de cortar columnas.
    """
    global _scale, _system_scale
    # `tk scaling` son pixeles por punto, y un punto es 1/72 de pulgada.
    _system_scale = float(root.tk.call("tk", "scaling")) * 72 / BASE_DPI
    _left, _top, width, height = work_area(root)
    frame = _frame_size()
    _scale = fit_scale(_system_scale, (width - frame[0], height - frame[1]))
    root.tk.call("tk", "scaling", _scale * BASE_DPI / 72)


def _frame_size() -> tuple[int, int]:
    """Marco de la ventana. Lo dibuja Windows, asi que va con su escala."""
    return round(FRAME_WIDTH * _system_scale), round(FRAME_HEIGHT * _system_scale)


def px(*values: int):
    """Convierte medidas pensadas al 100 % a pixeles de esta pantalla.

    Con un valor devuelve un entero y con varios una tupla, que es la forma que
    piden `padx`, `pady` y `padding`.
    """
    scaled = tuple(round(value * _scale) for value in values)
    return scaled[0] if len(scaled) == 1 else scaled


def work_area(window: tk.Misc) -> tuple[int, int, int, int]:
    """Zona util de la pantalla, sin la barra de tareas: `(x, y, ancho, alto)`."""
    rect = wintypes.RECT()
    try:
        if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
    except (AttributeError, OSError):
        pass
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight() - round(48 * _system_scale)


def fit_size(
    wanted: tuple[int, int],
    minimum: tuple[int, int],
    available: tuple[int, int],
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Tamano con el que abrir y tamano minimo, sin pasarse nunca de lo que cabe."""
    size = (min(wanted[0], available[0]), min(wanted[1], available[1]))
    return size, (min(minimum[0], size[0]), min(minimum[1], size[1]))


def fit_window(window: tk.Tk | tk.Toplevel, wanted: tuple[int, int], minimum: tuple[int, int]) -> None:
    """Da tamano a una ventana sin que se salga de la pantalla, y la centra.

    Las medidas van al 100 %. El minimo tambien se recorta: uno mas grande que
    la pantalla deja los botones fuera y no hay forma de encogerla.
    """
    left, top, width, height = work_area(window)
    frame = _frame_size()
    size, smallest = fit_size(px(*wanted), px(*minimum), (width - frame[0], height - frame[1]))
    x = left + max(0, (width - size[0] - frame[0]) // 2)
    y = top + max(0, (height - size[1] - frame[1]) // 2)
    window.geometry(f"{size[0]}x{size[1]}+{x}+{y}")
    window.minsize(*smallest)


def wrap_to_width(label: ttk.Label) -> None:
    """Hace que un texto parta las lineas segun el ancho que tenga en cada momento.

    La etiqueta tiene que ir con `sticky="ew"`: con un `wraplength` fijo, el
    texto se cortaba al encoger la ventana y desaprovechaba sitio al agrandarla.
    """
    label.bind("<Configure>", lambda event: label.configure(wraplength=max(1, event.width)))
