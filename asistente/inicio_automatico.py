# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Iniciar Kuruf al encender el equipo.

Windows: igual que NVDA, un valor en la clave Run del usuario (no pide permiso
de administrador). Linux: un archivo .desktop en ~/.config/autostart, como Orca.

Desde 0.2.5 el valor se llama "Kuruf" (antes "AsistenteVozAccesible") y el
archivo de Linux kuruf.desktop (antes asistente-voz.desktop). Al activar o
desactivar se quita siempre la entrada vieja, para que no quede repetida.
"""

import os
import sys
from pathlib import Path

from .configuracion import PROYECTO

CLAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE_VALOR = "Kuruf"
NOMBRE_VALOR_VIEJO = "AsistenteVozAccesible"
_AUTOSTART = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "autostart"
ARCHIVO_LINUX = _AUTOSTART / "kuruf.desktop"
ARCHIVO_LINUX_VIEJO = _AUTOSTART / "asistente-voz.desktop"
LANZADOR_LINUX = "/usr/bin/kuruf"


def comando():
    """Línea que arranca Kuruf sin consola."""
    if getattr(sys, "frozen", False):  # instalado con el instalador: Kuruf.exe
        return f'"{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    ejecutable = pythonw if pythonw.exists() else Path(sys.executable)
    return f'"{ejecutable}" "{PROYECTO / "iniciar.pyw"}"'


def _leer_valor(nombre):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN) as k:
            valor, _ = winreg.QueryValueEx(k, nombre)
            return valor
    except FileNotFoundError:
        return None


def _borrar_valor(nombre):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, nombre)
    except FileNotFoundError:
        pass


def esta_activo():
    if sys.platform == "win32":
        return bool(_leer_valor(NOMBRE_VALOR))
    return ARCHIVO_LINUX.exists()


def quitar_viejo():
    """Quita la entrada de inicio automático de las versiones anteriores (0.2.4 y antes)."""
    if sys.platform == "win32":
        if _leer_valor(NOMBRE_VALOR_VIEJO) is not None:
            _borrar_valor(NOMBRE_VALOR_VIEJO)
            return True
        return False
    if ARCHIVO_LINUX_VIEJO.exists():
        ARCHIVO_LINUX_VIEJO.unlink()
        return True
    return False


def activar():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, NOMBRE_VALOR, 0, winreg.REG_SZ, comando())
    else:
        ARCHIVO_LINUX.parent.mkdir(parents=True, exist_ok=True)
        # Instalado con el paquete .deb: existe /usr/bin/kuruf.
        exec_ = (LANZADOR_LINUX if Path(LANZADOR_LINUX).exists()
                 else f"{sys.executable} {PROYECTO / 'iniciar.pyw'}")
        ARCHIVO_LINUX.write_text(
            "[Desktop Entry]\nType=Application\nName=Kuruf\n"
            f"Exec={exec_}\nIcon=kuruf\nNoDisplay=true\n"
            # 0.2.11: MATE (y GNOME) lo arrancan unos segundos después, cuando Orca ya está.
            "X-MATE-Autostart-enabled=true\nX-MATE-Autostart-Delay=5\n"
            "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n",
            encoding="utf-8")
    quitar_viejo()


def desactivar():
    if sys.platform == "win32":
        _borrar_valor(NOMBRE_VALOR)
    elif ARCHIVO_LINUX.exists():
        ARCHIVO_LINUX.unlink()
    quitar_viejo()


def aplicar(activo):
    """Deja el inicio automático como dice la configuración (y con la ruta al día)."""
    if activo:
        activar()
    else:
        desactivar()
