"""Punto de entrada de La Tecla Justa."""

import ctypes

from ui.app import APP_TITLE, WINDOW_TITLE, TypingGameApp
from ui.ventana import enable_dpi_awareness
from utils.logger_config import log_event, log_exception
from utils.paths import APP_DIR
from utils.windows import claim_instance, show_message, show_open_window


def set_taskbar_identity() -> None:
    """Separa el juego de Python en la barra de tareas, para que use su icono."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("spaizor.LaTeclaJusta")
    except (AttributeError, OSError):
        pass


def main() -> None:
    """Abre la ventana del juego dejando constancia en `info.log`."""
    # Dos copias a la vez se pisan el historial: cada una guarda entero el que
    # tiene en memoria. La segunda solo trae al frente la primera.
    if not claim_instance(APP_DIR):
        log_event("PROGRAMA_YA_ABIERTO")
        if not show_open_window(WINDOW_TITLE):
            show_message(APP_TITLE, "El juego ya está abierto.")
        return

    log_event("PROGRAMA_ABIERTO")
    set_taskbar_identity()
    # Antes de crear la ventana: despues, Windows ya ha decidido estirarla.
    enable_dpi_awareness()
    try:
        app = TypingGameApp()
        app.mainloop()
    except BaseException as exc:
        log_exception("ERROR_NO_CONTROLADO", exc)
        raise
    finally:
        log_event("PROGRAMA_CERRADO")


if __name__ == "__main__":
    main()
