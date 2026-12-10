# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Lectores de pantalla: saber si hay uno funcionando y, en Linux, activar Orca.

En Windows se pregunta a Windows (SPI_GETSCREENREADER: NVDA, JAWS y el Narrador
lo avisan). En Linux se busca el proceso de Orca y la opción de GNOME/Cinnamon
que lo deja encendido.
"""

import logging
import shutil
import subprocess
import sys

log = logging.getLogger(__name__)

PREGUNTA_ORCA = ("No hay un lector de pantalla funcionando. ¿Quieres que active Orca, el lector "
                 "de pantalla de Linux? Aprieta Enter para activarlo, o Escape para seguir sin él.")

# Opciones de escritorio que dejan Orca encendido al entrar a la sesión.
OPCIONES_ORCA = [("org.gnome.desktop.a11y.applications", "screen-reader-enabled"),
                 ("org.cinnamon.desktop.a11y.applications", "screen-reader-enabled")]


def _correr(args, tiempo=3):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=tiempo)
    except (OSError, subprocess.SubprocessError):
        return None


def orca_funcionando():
    """0.2.10: se busca en /proc, sin abrir otro programa (antes, pgrep cada 3 segundos)."""
    import os

    try:
        for pid in os.listdir("/proc"):
            if pid.isdigit():
                try:
                    with open(f"/proc/{pid}/comm", encoding="utf-8", errors="replace") as f:
                        if f.read().strip() == "orca":
                            return True
                except OSError:
                    continue
        return False
    except OSError:
        pass
    if not shutil.which("pgrep"):
        return False
    r = _correr(["pgrep", "-x", "orca"])
    return bool(r and r.returncode == 0)


def lector_activo():
    """True si hay un lector de pantalla funcionando."""
    if sys.platform == "win32":
        import ctypes

        activo = ctypes.c_int(0)
        ctypes.windll.user32.SystemParametersInfoW(0x0046, 0, ctypes.byref(activo), 0)
        return bool(activo.value)
    return orca_funcionando()


def debe_ofrecer_orca():
    """En Linux, sin lector de pantalla y con Orca instalado."""
    return sys.platform != "win32" and bool(shutil.which("orca")) and not lector_activo()


def activar_orca():
    """Enciende Orca ahora y lo deja encendido para las próximas sesiones."""
    if shutil.which("gsettings"):
        for esquema, clave in OPCIONES_ORCA:
            _correr(["gsettings", "set", esquema, clave, "true"])
    if orca_funcionando():
        return True
    try:
        subprocess.Popen(["orca", "--replace"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        log.exception("No se pudo abrir Orca")
        return False
