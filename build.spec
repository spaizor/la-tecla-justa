# -*- mode: python ; coding: utf-8 -*-

import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)


project_dir = Path(SPECPATH).resolve()
icon_file = project_dir / "icono.ico"
readme_file = project_dir / "README.md"

# La version se lee del codigo con una expresion regular y no importando
# `utils.version`, porque al interpretar el `.spec` la carpeta del proyecto no
# tiene por que estar en `sys.path`: `pathex` la anade para el analisis, que
# viene despues.
version_source = (project_dir / "utils" / "version.py").read_text(encoding="utf-8")
app_version = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', version_source).group(1)
# El recurso de Windows exige cuatro numeros: `1.5` se completa con ceros.
version_numbers = tuple(int(parte) for parte in app_version.split("."))[:4]
version_numbers += (0,) * (4 - len(version_numbers))

# Un ejecutable sin informacion de version ni firma puntua peor en las
# heuristicas de los antivirus, que es lo que hizo que Defender pusiera el
# `.exe` en cuarentena por `Behavior:Win32/DefenseEvasion.A!ml`. Esto no lo
# arregla del todo (para eso hace falta firmarlo), pero le da al fichero los
# datos que cualquier programa legitimo lleva y que el malware empaquetado
# suele dejar en blanco. Se construye aqui en vez de en un `version_info.txt`
# aparte para que la version no viva en un sitio mas y se quede desfasada.
version_info = VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=version_numbers,
        prodvers=version_numbers,
        mask=0x3F,
        flags=0x0,
        OS=0x40004,  # NT y Win32
        fileType=0x1,  # aplicacion
        subtype=0x0,
    ),
    kids=[
        StringFileInfo(
            [
                StringTable(
                    "0c0a04b0",  # espanol de Espana, Unicode
                    [
                        StringStruct("CompanyName", "spaizor"),
                        StringStruct("FileDescription", "La Tecla Justa"),
                        StringStruct("FileVersion", app_version),
                        StringStruct("InternalName", "La Tecla Justa"),
                        StringStruct("OriginalFilename", "La Tecla Justa.exe"),
                        StringStruct("ProductName", "La Tecla Justa"),
                        StringStruct("ProductVersion", app_version),
                        StringStruct(
                            "LegalCopyright",
                            "Copyright (c) 2026 spaizor. Licencia MIT.",
                        ),
                    ],
                )
            ]
        ),
        VarFileInfo([VarStruct("Translation", [0x0C0A, 1200])]),
    ],
)


a = Analysis(
    ["main.py"],
    pathex=[str(project_dir)],
    binaries=[],
    # El README viaja dentro del .exe porque la etiqueta de version lo abre, y
    # `web/` es la pagina que pinta el juego. Las frases no hace falta
    # incluirlas: son un modulo Python y entran solas.
    datas=[
        (str(readme_file), "."),
        # El mismo icono del .exe, para la ventana.
        (str(icon_file), "."),
        (str(project_dir / "web"), "web"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # El juego no usa Tkinter. OpenSSL no se puede quitar aunque no se conecte a
    # nada: pywebview importa `ssl` al arrancar y sin el no abre.
    excludes=["tkinter", "_tkinter"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="La Tecla Justa",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # Sin UPX: comprimir el ejecutable es una de las senales que mas pesan en
    # las heuristicas de los antivirus, y aqui no ahorra nada que importe.
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    icon=str(icon_file),
    version=version_info,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="La Tecla Justa",
)

# Windows marca como bajado de internet todo lo que sale de un ZIP descargado, y
# .NET no carga las DLL marcadas: la ventana no abriria. Este fichero, que tiene
# que ir junto al `.exe` y no en `_internal`, es como .NET permite aceptarlas.
(Path(DISTPATH) / "La Tecla Justa" / "La Tecla Justa.exe.config").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    "<configuration>\n"
    "  <runtime>\n"
    '    <loadFromRemoteSources enabled="true"/>\n'
    "  </runtime>\n"
    "</configuration>\n",
    encoding="utf-8",
)
