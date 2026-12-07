# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.5: qué K mostrar en la bandeja (junto al reloj), según el tema.

- Tema oscuro o alto contraste: K blanca (kuruf-blanca.ico).
- Tema claro: K negra (kuruf-negra.ico).
- Linux, o si no se puede leer el tema: la K negra con borde blanco (kuruf.ico),
  que se ve en cualquier fondo.

En Windows se lee SystemUsesLightTheme (el tema de la barra de tareas) en
HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize, y si el
contraste alto está activo (SystemParametersInfo con SPI_GETHIGHCONTRAST).
La bandeja lo revisa cada pocos segundos, así que cambia sola si cambia el tema.
"""

import sys

from .configuracion import PROYECTO

ICONOS = PROYECTO / "iconos"
CLAVE_TEMA = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

NEGRA = "kuruf-negra.ico"
BLANCA = "kuruf-blanca.ico"
CON_BORDE = "kuruf.ico"


def elegir(claro, alto_contraste):
    """Nombre del archivo del ícono. claro: True, False o None (no se sabe)."""
    if alto_contraste:
        return BLANCA
    if claro is None:
        return CON_BORDE
    return NEGRA if claro else BLANCA


def tema_claro():
    """True si la barra de tareas usa tema claro, False si oscuro, None si no se sabe."""
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_TEMA) as k:
            valor, _ = winreg.QueryValueEx(k, "SystemUsesLightTheme")
            return bool(valor)
    except OSError:
        # Windows 10 antiguo, sin el valor: la barra de tareas era oscura.
        return False


def alto_contraste():
    """True si el contraste alto de Windows está activo."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    class HIGHCONTRASTW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwFlags", wintypes.DWORD),
                    ("lpszDefaultScheme", wintypes.LPWSTR)]

    SPI_GETHIGHCONTRAST = 0x0042
    HCF_HIGHCONTRASTON = 0x0001
    hc = HIGHCONTRASTW()
    hc.cbSize = ctypes.sizeof(HIGHCONTRASTW)
    try:
        ok = ctypes.windll.user32.SystemParametersInfoW(SPI_GETHIGHCONTRAST, hc.cbSize, ctypes.byref(hc), 0)
    except (AttributeError, OSError):
        return False
    return bool(ok) and bool(hc.dwFlags & HCF_HIGHCONTRASTON)


def archivo_actual():
    """Ruta del .ico que corresponde al tema de ahora (si falta, el de borde)."""
    ruta = ICONOS / elegir(tema_claro(), alto_contraste())
    return ruta if ruta.exists() else ICONOS / CON_BORDE


def tamano_bandeja():
    """Tamaño en píxeles de los íconos chicos (16 a 100 %, 20 a 125 %, 24 a 150 %...)."""
    if sys.platform == "win32":
        try:
            import ctypes

            n = ctypes.windll.user32.GetSystemMetrics(49)  # SM_CXSMICON
            if n > 0:
                return n
        except (AttributeError, OSError):
            pass
    return 16
