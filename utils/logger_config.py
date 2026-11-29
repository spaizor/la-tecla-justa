"""Registro de actividad del juego en `info.log`.

Vive en `utils` y no en `core` a proposito: `core` no depende de nada del
proyecto y sus modulos se prueban sin tocar disco. El log lo escriben el punto
de entrada y la interfaz, que son los que saben cuando abre el programa, cuando
termina una partida y cuando algo ha fallado.
"""

from __future__ import annotations

import logging
from pathlib import Path

from utils.paths import APP_DIR

LOG_FILE = "info.log"
LOGGER_NAME = "la_tecla_justa"


def log_path() -> Path:
    """Devuelve la ruta del archivo de registro.

    Cuelga de `APP_DIR`, igual que el historial, para que dentro del `.exe`
    quede junto al ejecutable y no en la carpeta temporal que PyInstaller borra
    al cerrar, que es justo cuando interesa poder leerlo.
    """
    return APP_DIR / LOG_FILE


def get_logger() -> logging.Logger:
    """Crea o devuelve el logger compartido por toda la aplicacion."""
    logger = logging.getLogger(LOGGER_NAME)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    try:
        handler: logging.Handler = logging.FileHandler(log_path(), encoding="utf-8")
    except OSError:
        # Sin permiso de escritura el juego sigue sin log: se puede jugar igual
        # y la ventana avisa al abrir. Antes el fallo saltaba aqui, antes de que
        # hubiera ventana donde contarlo.
        handler = logging.NullHandler()
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)
    return logger


def log_event(action: str, **details: object) -> None:
    """Registra un acontecimiento con sus datos en `clave=valor`."""
    if details:
        extra = " | ".join(f"{key}={value}" for key, value in details.items())
        get_logger().info("%s | %s", action, extra)
    else:
        get_logger().info(action)


def log_warning(action: str, detail: object) -> None:
    """Registra algo que no ha ido bien pero no impide seguir jugando."""
    get_logger().warning("%s | %s", action, detail)


def log_exception(context: str, exception: BaseException) -> None:
    """Registra una excepcion con su traza completa."""
    get_logger().error(
        "%s | %s: %s",
        context,
        type(exception).__name__,
        exception,
        exc_info=(type(exception), exception, exception.__traceback__),
    )
