# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Iniciar el asistente al encender el equipo.

Windows: igual que NVDA, un valor en la clave Run del usuario (no pide permiso
de administrador). Linux: un archivo .desktop en ~/.config/autostart, como Orca.
"""

import os
import sys
from pathlib import Path

from .configuracion import PROYECTO

CLAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE_VALOR = "AsistenteVozAccesible"
ARCHIVO_LINUX = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "autostart" / "asistente-voz.desktop"


def comando():
    """Línea que arranca el asistente sin consola."""
    if getattr(sys, "frozen", False):  # instalado con el instalador: AsistenteVoz.exe
        return f'"{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    ejecutable = pythonw if pythonw.exists() else Path(sys.executable)
    return f'"{ejecutable}" "{PROYECTO / "iniciar.pyw"}"'


def esta_activo():
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN) as k:
                valor, _ = winreg.QueryValueEx(k, NOMBRE_VALOR)
                return bool(valor)
        except FileNotFoundError:
            return False
    return ARCHIVO_LINUX.exists()


def activar():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, NOMBRE_VALOR, 0, winreg.REG_SZ, comando())
    else:
        ARCHIVO_LINUX.parent.mkdir(parents=True, exist_ok=True)
        # Instalado con el paquete .deb: existe /usr/bin/asistente-voz.
        exec_ = ("/usr/bin/asistente-voz" if Path("/usr/bin/asistente-voz").exists()
                 else f"{sys.executable} {PROYECTO / 'iniciar.pyw'}")
        ARCHIVO_LINUX.write_text(
            "[Desktop Entry]\nType=Application\nName=Asistente de voz\n"
            f"Exec={exec_}\nNoDisplay=true\n",
            encoding="utf-8")


def desactivar():
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, NOMBRE_VALOR)
        except FileNotFoundError:
            pass
    elif ARCHIVO_LINUX.exists():
        ARCHIVO_LINUX.unlink()


def aplicar(activo):
    """Deja el inicio automático como dice la configuración (y con la ruta al día)."""
    if activo:
        activar()
    else:
        desactivar()
