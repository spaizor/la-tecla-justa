"""Lectura, escritura atomica y rescate de ficheros JSON.

La usan el historial y los ajustes: los dos se reescriben enteros en cada
guardado, asi que un corte a mitad de escritura no puede dejar un JSON a medias
en el sitio del bueno.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def read_json(path: Path) -> object:
    """Lee un JSON. Levanta `OSError` o `ValueError` si no se puede.

    Con `utf-8-sig` y no `utf-8` porque el Bloc de notas o PowerShell pueden
    guardar el fichero con BOM: el contenido esta entero, y sin esto se tomaba
    por estropeado.
    """
    return json.loads(path.read_text(encoding="utf-8-sig"))


def quarantine_file(path: Path) -> Path | None:
    """Aparta un fichero ilegible como `.bak` y devuelve la copia.

    No se borra nada: el fichero estropeado se puede abrir a mano y casi
    siempre queda dentro la mayor parte de los datos. Y al quitarlo de en
    medio, el siguiente guardado crea un fichero nuevo en vez de
    escribir encima del unico ejemplar que quedaba. Si ya habia una copia de
    otra vez no se pisa: la nueva lleva numero (`.bak2`, `.bak3`...).
    """
    backup_path = path.with_name(f"{path.name}.bak")
    number = 2
    while backup_path.exists():
        backup_path = path.with_name(f"{path.name}.bak{number}")
        number += 1
    try:
        os.replace(path, backup_path)
    except OSError:
        return None
    return backup_path


def write_json_atomic(path: Path, data: object) -> None:
    """Guarda `data` como JSON sin dejar nunca el fichero a medias.

    Escribe un temporal en la misma carpeta, lo baja a disco y solo entonces
    reemplaza el fichero bueno, asi que un corte a mitad de escritura deja el
    anterior intacto. El temporal se limpia si algo falla, para no dejar basura
    al lado del ejecutable.
    """
    temp_path = path.with_name(f"{path.name}.tmp")
    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, path)
    except OSError:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
