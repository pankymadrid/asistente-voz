# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Colores de las ventanas (pendiente de version-0.2.md).

- "sistema" (por defecto): sigue a Windows. Si Windows usa alto contraste, no
  se toca nada (Windows ya pinta todo). Si usa el modo oscuro para las
  aplicaciones, se usa la paleta oscura. Si no, los colores normales.
- "normal", "oscuro" (letras blancas) y "alto_contraste" se eligen a mano.
"""

import ctypes
import sys

PALETAS = {
    # modo: (fondo, letras, fondo de los campos, letras de los campos)
    "oscuro": ((30, 30, 30), (255, 255, 255), (45, 45, 45), (255, 255, 255)),
    "alto_contraste": ((0, 0, 0), (255, 255, 255), (0, 0, 0), (255, 255, 0)),
}


def windows_alto_contraste():
    if sys.platform != "win32":
        return False
    from ctypes import wintypes

    class HIGHCONTRASTW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwFlags", wintypes.DWORD),
                    ("lpszDefaultScheme", wintypes.LPWSTR)]

    hc = HIGHCONTRASTW(ctypes.sizeof(HIGHCONTRASTW), 0, None)
    if not ctypes.windll.user32.SystemParametersInfoW(0x42, hc.cbSize, ctypes.byref(hc), 0):
        return False
    return bool(hc.dwFlags & 0x1)  # HCF_HIGHCONTRASTON


def windows_modo_oscuro():
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            valor, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return valor == 0
    except OSError:
        return False


def modo_efectivo(modo):
    """La paleta que se usa de verdad: None (colores de Windows), 'oscuro' o 'alto_contraste'."""
    if modo == "sistema":
        if windows_alto_contraste():
            return None
        return "oscuro" if windows_modo_oscuro() else None
    if modo in PALETAS:
        return modo
    return None


def aplicar(ventana, modo):
    """Pinta la ventana y todos sus controles con la paleta elegida."""
    import wx

    paleta = PALETAS.get(modo_efectivo(modo))
    if paleta is None:
        return
    fondo, letras, fondo_campo, letras_campo = (wx.Colour(*c) for c in paleta)

    def pintar(control):
        if isinstance(control, (wx.TextCtrl, wx.ListBox, wx.Choice, wx.ComboBox, wx.CheckListBox)):
            control.SetBackgroundColour(fondo_campo)
            control.SetForegroundColour(letras_campo)
        else:
            control.SetBackgroundColour(fondo)
            control.SetForegroundColour(letras)
        for hijo in control.GetChildren():
            pintar(hijo)

    pintar(ventana)
    ventana.Refresh()
