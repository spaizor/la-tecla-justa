"""Punto de entrada de La Tecla Justa."""

from ui.app import TypingGameApp
from utils.logger_config import log_event, log_exception


def main() -> None:
    """Abre la ventana del juego dejando constancia en `info.log`."""
    log_event("PROGRAMA_ABIERTO")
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
