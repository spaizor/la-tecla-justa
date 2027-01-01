"""Punto de entrada de La Tecla Justa."""

from app.ventana import WINDOW_TITLE, run
from utils.logger_config import log_event, log_exception
from utils.paths import APP_DIR
from utils.version import APP_TITLE
from utils.windows import claim_instance, set_taskbar_identity, show_message, show_open_window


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
    try:
        run()
    except BaseException as exc:
        log_exception("ERROR_NO_CONTROLADO", exc)
        raise
    finally:
        log_event("PROGRAMA_CERRADO")


if __name__ == "__main__":
    main()
