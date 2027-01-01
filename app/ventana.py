"""Ventana del juego: la pagina de `web/` dentro de pywebview.

La pagina se abre como fichero (`file://`) y no por el servidor local que trae
pywebview: no hace falta, y asi el juego no abre ningun puerto.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from threading import Thread

import webview

from app.api import GameApi
from utils.logger_config import log_exception, log_warning
from utils.paths import resource_path
from utils.version import APP_TITLE, APP_VERSION
from utils.windows import show_message

# El titulo de la barra. Con el se busca la ventana que ya este abierta.
WINDOW_TITLE = f"{APP_TITLE} v{APP_VERSION}"
PAGE = "web/index.html"
# El fondo de cada estilo, para la ventana mientras carga la pagina.
BACKGROUNDS = {"juguete": "#ffd65c", "recreativa": "#220a2b", "papel": "#8fd6ee"}
ICON_FILE = "icono.ico"
# Medidas al 100 % de escala: pywebview las multiplica por la de Windows.
WINDOW_SIZE = (1280, 800)
WINDOW_MIN_SIZE = (860, 500)
SPI_GETWORKAREA = 0x0030
# Lo que se espera a la pagina al cerrar antes de cerrar sin ella.
CLOSE_TIMEOUT = 2.0


def work_area() -> tuple[int, int]:
    """Ancho y alto utiles de la pantalla, sin la barra de tareas.

    Se pregunta antes de arrancar pywebview: hasta entonces Windows responde en
    medidas al 100 %, que son las que pide `create_window`.
    """
    rect = wintypes.RECT()
    try:
        if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            return rect.right - rect.left, rect.bottom - rect.top
    except (AttributeError, OSError):
        pass
    return WINDOW_SIZE[0], WINDOW_SIZE[1]


class GameWindow:
    """Abre la ventana y se encarga de que al cerrarla no se pierda la partida."""

    def __init__(self, api: GameApi) -> None:
        self.api = api
        self.can_close = False
        # Con el borde y la barra de titulo incluidos, sin salirse de la pantalla.
        width, height = (min(wanted, free) for wanted, free in zip(WINDOW_SIZE, work_area(), strict=True))
        self.window = webview.create_window(
            WINDOW_TITLE,
            f"{resource_path(PAGE).as_uri()}#{api._style}",
            js_api=api,
            width=width,
            height=height,
            min_size=WINDOW_MIN_SIZE,
            background_color=BACKGROUNDS[api._style],
        )
        self.window.events.closing += self._on_closing

    def _on_closing(self) -> bool:
        """Deja cerrar solo cuando la partida a medias ya esta guardada.

        Este aviso llega en el hilo de la ventana, y preguntar algo a la pagina
        desde el lo bloquea: se cancela el cierre, se guarda en otro hilo y ese
        vuelve a cerrar.
        """
        if self.can_close:
            return True
        Thread(target=self._save_and_close, daemon=True).start()
        return False

    def _save_and_close(self) -> None:
        """Guarda y cierra. Pase lo que pase se cierra, aunque la pagina no responda."""
        saving = Thread(target=self._save, daemon=True)
        saving.start()
        saving.join(CLOSE_TIMEOUT)
        if saving.is_alive():
            log_warning("CIERRE_SIN_RESPUESTA", "la pagina no ha contestado")
        self.can_close = True
        self.window.destroy()

    def _save(self) -> None:
        try:
            game = self.window.evaluate_js("leaveGame()")
            if game:
                self.api.finish(game["typed"], game["seconds"], False)
            self.api._save_preferences()
        except Exception as exc:
            log_exception("ERROR_AL_CERRAR", exc)


def run() -> None:
    """Abre la ventana y no vuelve hasta que se cierra."""
    from webview.platforms import winforms

    if not winforms.is_chromium:
        # Sin WebView2, pywebview tira del motor de Internet Explorer, que no
        # entiende la pagina. Viene con Windows 11 y con casi todos los 10.
        log_warning("SIN_WEBVIEW2", "no esta instalado")
        show_message(
            APP_TITLE,
            "Falta un componente de Windows, Microsoft Edge WebView2, para poder abrir el juego.\n\n"
            "Es gratuito y se descarga de:\nhttps://developer.microsoft.com/microsoft-edge/webview2",
        )
        return
    GameWindow(GameApi())
    icon = resource_path(ICON_FILE)
    webview.start(icon=str(icon) if icon else None)
