# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.9: traer una ventana de Kuruf al frente con el foco del teclado,
aunque otro programa (Brave, el Bloc de notas, la PowerShell) esté adelante.

Windows no deja que un programa en segundo plano se ponga adelante solo
(protección del foco): SetForegroundWindow falla en silencio y la ventana queda
detrás, o solo parpadea en la barra de tareas. Se prueba en este orden, y se
para apenas la ventana queda adelante:

1. SetForegroundWindow, sin más (funciona si Kuruf tiene permiso).
2. Unir la entrada del teclado con el hilo de la ventana del frente
   (AttachThreadInput), traerla y darle el foco, y separarlas.
3. Simular la tecla Alt mientras se cambia la ventana: Windows lo trata como
   si la persona hubiera usado el teclado y deja cambiar el foco. El Alt se
   suelta ya con la ventana de Kuruf adelante, así no abre el menú del
   programa de atrás.

Si el programa del frente corre como administrador, Windows tampoco deja que
Kuruf reciba sus teclas (eso se explica en la ayuda).
"""

import ctypes
import logging
import sys
import time

log = logging.getLogger(__name__)

VK_MENU = 0x12
KEYEVENTF_EXTENDEDKEY = 0x1
KEYEVENTF_KEYUP = 0x2
SW_RESTORE = 9
ASFW_ANY = -1
GA_ROOT = 2

_user32 = None


def _u():
    """user32 con los tipos correctos (las ventanas son punteros en 64 bits)."""
    global _user32
    if _user32 is None:
        from ctypes import wintypes

        u = ctypes.WinDLL("user32", use_last_error=True)
        H = wintypes.HWND
        for nombre, args, res in [
            ("GetForegroundWindow", [], H),
            ("SetForegroundWindow", [H], wintypes.BOOL),
            ("BringWindowToTop", [H], wintypes.BOOL),
            ("SetActiveWindow", [H], H),
            ("SetFocus", [H], H),
            ("IsIconic", [H], wintypes.BOOL),
            ("IsWindow", [H], wintypes.BOOL),
            ("ShowWindow", [H, ctypes.c_int], wintypes.BOOL),
            ("GetAncestor", [H, wintypes.UINT], H),
            ("GetWindowThreadProcessId", [H, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
            ("AttachThreadInput", [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL], wintypes.BOOL),
            ("AllowSetForegroundWindow", [wintypes.DWORD], wintypes.BOOL),
            ("keybd_event", [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t], None),
        ]:
            f = getattr(u, nombre)
            f.argtypes, f.restype = args, res
        _user32 = u
    return _user32


def _raiz(hwnd):
    if not hwnd:
        return None
    return _u().GetAncestor(hwnd, GA_ROOT) or hwnd


def esta_al_frente(hwnd):
    """True si la ventana (o una de sus hijas) es la del frente."""
    if sys.platform != "win32" or not hwnd:
        return False
    return _raiz(_u().GetForegroundWindow()) == _raiz(hwnd)


def permitir_primer_plano():
    """Desde el gancho del teclado, justo al recibir un atajo: Kuruf acaba de recibir
    la tecla, así que Windows le deja pasar ese permiso al propio Kuruf."""
    if sys.platform == "win32":
        try:
            _u().AllowSetForegroundWindow(ctypes.c_uint32(ASFW_ANY).value)
        except Exception:
            pass


def _con_entrada_unida(hwnd):
    u = _u()
    kernel32 = ctypes.windll.kernel32
    adelante = u.GetForegroundWindow()
    hilo_adelante = u.GetWindowThreadProcessId(adelante, None) if adelante else 0
    hilo_propio = kernel32.GetCurrentThreadId()
    unidos = bool(hilo_adelante and hilo_adelante != hilo_propio
                  and u.AttachThreadInput(hilo_propio, hilo_adelante, True))
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
        u.SetActiveWindow(hwnd)
        u.SetFocus(hwnd)
    finally:
        if unidos:
            u.AttachThreadInput(hilo_propio, hilo_adelante, False)


def _con_alt(hwnd):
    u = _u()
    u.keybd_event(VK_MENU, 0, KEYEVENTF_EXTENDEDKEY, 0)
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
    finally:
        u.keybd_event(VK_MENU, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def forzar_primer_plano(hwnd):
    """Pone la ventana adelante con el foco del teclado. Devuelve el paso que funcionó
    ("directo", "unida", "alt") o None si Windows no lo permitió."""
    if sys.platform != "win32" or not hwnd:
        return None
    u = _u()
    if not u.IsWindow(hwnd):
        return None
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, SW_RESTORE)
    if esta_al_frente(hwnd):
        return "directo"
    u.SetForegroundWindow(hwnd)
    if esta_al_frente(hwnd):
        return "directo"
    for nombre, paso in (("unida", _con_entrada_unida), ("alt", _con_alt)):
        try:
            paso(hwnd)
        except Exception:
            log.exception("Error al traer la ventana al frente (%s)", nombre)
        for _ in range(5):  # Windows a veces tarda unos milisegundos
            if esta_al_frente(hwnd):
                return nombre
            time.sleep(0.01)
    return None
