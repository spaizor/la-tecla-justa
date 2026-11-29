"""Punto de entrada de La Tecla Justa."""

import ctypes

from ui.app import TypingGameApp
from ui.ventana import enable_dpi_awareness
from utils.logger_config import log_event, log_exception


def set_taskbar_identity() -> None:
    """Separa el juego de Python en la barra de tareas, para que use su icono."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("spaizor.LaTeclaJusta")
    except (AttributeError, OSError):
        pass


def main() -> None:
    """Abre la ventana del juego dejando constancia en `info.log`."""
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
