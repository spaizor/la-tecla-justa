"""Lo que se le pregunta directamente a Windows, sin pasar por la ventana."""

from __future__ import annotations

import ctypes
import os
import zlib
from ctypes import wintypes
from pathlib import Path

VK_CAPITAL = 0x14
SW_RESTORE = 9
ERROR_ALREADY_EXISTS = 183
MB_ICONINFORMATION = 0x40
MB_SETFOREGROUND = 0x10000

# El mutex vive lo que viva el proceso: si se soltara, otra copia podria abrirse.
_instance_mutex: int | None = None


def set_taskbar_identity() -> None:
    """Separa el juego de Python en la barra de tareas, para que use su icono."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("spaizor.LaTeclaJusta")
    except (AttributeError, OSError):
        pass


def caps_lock_on() -> bool:
    """Indica si Bloq Mayus esta activado."""
    try:
        return bool(ctypes.windll.user32.GetKeyState(VK_CAPITAL) & 1)
    except (AttributeError, OSError):
        return False


def instance_name(folder: Path) -> str:
    """Nombre del mutex de una carpeta del juego, se escriba como se escriba.

    Va por carpeta porque lo que no se puede compartir son los datos, que estan
    en ella: dos copias en carpetas distintas no se molestan. Con un CRC basta
    para distinguirlas.
    """
    path = os.path.normcase(os.path.abspath(folder))
    return f"Local\\LaTeclaJusta_{zlib.crc32(path.encode('utf-8')):08x}"


def claim_instance(folder: Path) -> bool:
    """Se queda con la carpeta y devuelve si nadie la tenia ya.

    Windows suelta el mutex al acabar el proceso, aunque se cierre de mala
    manera, asi que no puede quedarse puesto como pasaria con un fichero. Si
    algo falla se deja abrir: mejor dos ventanas que ninguna.
    """
    global _instance_mutex
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        ctypes.set_last_error(0)
        handle = kernel32.CreateMutexW(None, False, instance_name(folder))
    except (AttributeError, OSError):
        return True
    if not handle:
        return True
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return False
    _instance_mutex = handle
    return True


def show_open_window(title: str) -> bool:
    """Trae al frente la ventana con ese titulo. Devuelve si la ha encontrado."""
    try:
        user32 = ctypes.WinDLL("user32")
        user32.FindWindowW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR)
        user32.FindWindowW.restype = wintypes.HWND
        user32.IsIconic.argtypes = (wintypes.HWND,)
        user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
        user32.SetForegroundWindow.argtypes = (wintypes.HWND,)
        window = user32.FindWindowW(None, title)
        if not window:
            return False
        if user32.IsIconic(window):
            user32.ShowWindow(window, SW_RESTORE)
        user32.SetForegroundWindow(window)
    except (AttributeError, OSError):
        return False
    return True


def show_message(title: str, text: str) -> None:
    """Aviso de Windows, para cuando todavia no hay ventana del juego."""
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, MB_ICONINFORMATION | MB_SETFOREGROUND)
    except (AttributeError, OSError):
        pass
