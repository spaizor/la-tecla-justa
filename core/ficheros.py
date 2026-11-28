"""Escritura atomica de ficheros JSON.

La usan el historial y los ajustes: los dos se reescriben enteros en cada
guardado, asi que un corte a mitad de escritura no puede dejar un JSON a medias
en el sitio del bueno.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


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
