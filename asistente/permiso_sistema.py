# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Confirmar con la contraseña del equipo antes de dar permiso a una carpeta.

- Windows: la ventana de credenciales propia de Windows. Lo que se escribe
  va directo a Windows (LogonUser) para que lo revise. El asistente no guarda
  la contraseña, no la anota en el registro, nunca la convierte en texto de
  Python y borra de la memoria los datos de esa ventana apenas Windows responde.
  Además revisa que la cuenta confirmada sea la misma que está usando el equipo.
- Si la cuenta de Windows no tiene contraseña: se confirma con la tecla del
  asistente + Enter (eso lo maneja el núcleo).
- Linux: pkexec (polkit), la ventana de autenticación del sistema, que pide la
  contraseña de superusuario. El asistente nunca la ve.

confirmar(motivo) devuelve uno de:
  "ok", "cancelado", "incorrecta", "sin_contrasena", "no_disponible".
"""

import ctypes
import logging
import os
import shutil
import subprocess
import sys
import threading
import time

log = logging.getLogger(__name__)

OK = "ok"
CANCELADO = "cancelado"
INCORRECTA = "incorrecta"
SIN_CONTRASENA = "sin_contrasena"
NO_DISPONIBLE = "no_disponible"

TITULO = "Kuruf: confirma que eres tú"

ERROR_CANCELLED = 1223
ERROR_LOGON_FAILURE = 1326
ERROR_ACCOUNT_RESTRICTION = 1327
LOGON32_LOGON_INTERACTIVE = 2
LOGON32_PROVIDER_DEFAULT = 0
CREDUIWIN_ENUMERATE_CURRENT_USER = 0x200
CRED_PACK_PROTECTED_CREDENTIALS = 0x1


def confirmar(motivo, hwnd_padre=None):
    """Pide la contraseña del equipo. Nunca lanza errores: devuelve un estado."""
    try:
        if sys.platform == "win32":
            return _confirmar_windows(motivo, hwnd_padre)
        return _confirmar_linux(motivo)
    except Exception:
        log.exception("No se pudo pedir la contraseña del equipo")
        return NO_DISPONIBLE


# -------------------------------------------------------------------- Linux

def _confirmar_linux(motivo):
    pkexec = shutil.which("pkexec")
    if not pkexec:
        return NO_DISPONIBLE
    verdadero = shutil.which("true") or "/bin/true"
    r = subprocess.run([pkexec, verdadero], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if r.returncode == 0:
        return OK
    if r.returncode == 126:  # la persona cerró la ventana
        return CANCELADO
    return INCORRECTA


# ------------------------------------------------------------------ Windows

def _api():
    from ctypes import wintypes

    class CREDUI_INFOW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("hwndParent", wintypes.HWND),
                    ("pszMessageText", wintypes.LPCWSTR), ("pszCaptionText", wintypes.LPCWSTR),
                    ("hbmBanner", wintypes.HBITMAP)]

    credui = ctypes.WinDLL("credui", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    credui.CredUIPromptForWindowsCredentialsW.argtypes = [
        ctypes.POINTER(CREDUI_INFOW), wintypes.DWORD, ctypes.POINTER(wintypes.ULONG),
        ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.ULONG), ctypes.POINTER(wintypes.BOOL), wintypes.DWORD]
    credui.CredUIPromptForWindowsCredentialsW.restype = wintypes.DWORD
    credui.CredUnPackAuthenticationBufferW.argtypes = [
        wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
        wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
        wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
        ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
    credui.CredUnPackAuthenticationBufferW.restype = wintypes.BOOL
    advapi.LogonUserW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
                                  wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi.LogonUserW.restype = wintypes.BOOL
    return CREDUI_INFOW, credui, advapi


def _sid_de_token(token):
    import pywintypes
    import win32security

    h = pywintypes.HANDLE(int(token))
    try:
        return win32security.GetTokenInformation(h, win32security.TokenUser)[0]
    finally:
        h.Detach()


def _sid_propio():
    import win32api
    import win32security

    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32security.TOKEN_QUERY)
    return win32security.GetTokenInformation(token, win32security.TokenUser)[0]


def _cerrar(handle):
    ctypes.windll.kernel32.CloseHandle(handle)


def cuenta_sin_contrasena():
    """True si la cuenta de Windows actual no tiene contraseña."""
    if sys.platform != "win32":
        return False
    from ctypes import wintypes

    _, _, advapi = _api()
    usuario = os.environ.get("USERNAME", "")
    vacia = ctypes.create_unicode_buffer(1)
    token = wintypes.HANDLE()
    ok = advapi.LogonUserW(usuario, ".", vacia, LOGON32_LOGON_INTERACTIVE,
                           LOGON32_PROVIDER_DEFAULT, ctypes.byref(token))
    error = ctypes.get_last_error()
    if ok:
        _cerrar(token)
        return True
    return error == ERROR_ACCOUNT_RESTRICTION  # Windows no deja usar contraseñas vacías así


def _traer_ventana_credenciales():
    """La ventana de Windows puede abrirse detrás: la pone adelante para NVDA."""
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    propio = os.getpid()
    fin = time.time() + 8

    def buscar():
        encontrada = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def cada(hwnd, _):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == propio and user32.IsWindowVisible(hwnd):
                clase = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, clase, 256)
                if "Credential" in clase.value or clase.value == "#32770":
                    encontrada.append(hwnd)
                    return False
            return True

        user32.EnumWindows(cada, 0)
        return encontrada[0] if encontrada else None

    while time.time() < fin:
        hwnd = buscar()
        if hwnd:
            adelante = user32.GetForegroundWindow()
            if adelante == hwnd:
                return
            hilo_adelante = user32.GetWindowThreadProcessId(adelante, None)
            hilo_ventana = user32.GetWindowThreadProcessId(hwnd, None)
            unidos = hilo_adelante != hilo_ventana and user32.AttachThreadInput(
                hilo_ventana, hilo_adelante, True)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            if unidos:
                user32.AttachThreadInput(hilo_ventana, hilo_adelante, False)
            return
        time.sleep(0.1)


def _confirmar_windows(motivo, hwnd_padre):
    from ctypes import wintypes

    if cuenta_sin_contrasena():
        return SIN_CONTRASENA
    CREDUI_INFOW, credui, advapi = _api()
    info = CREDUI_INFOW(ctypes.sizeof(CREDUI_INFOW), hwnd_padre,
                        f"{motivo}\nEscribe la contraseña de tu cuenta de Windows. "
                        "Kuruf no la guarda: la revisa Windows.", TITULO, None)
    paquete = wintypes.ULONG(0)
    salida = ctypes.c_void_p()
    tamano = wintypes.ULONG(0)
    guardar = wintypes.BOOL(False)
    threading.Thread(target=_traer_ventana_credenciales, daemon=True).start()
    r = credui.CredUIPromptForWindowsCredentialsW(
        ctypes.byref(info), 0, ctypes.byref(paquete), None, 0, ctypes.byref(salida),
        ctypes.byref(tamano), ctypes.byref(guardar), CREDUIWIN_ENUMERATE_CURRENT_USER)
    if r == ERROR_CANCELLED:
        return CANCELADO
    if r != 0:
        log.error("La ventana de credenciales devolvió el error %s", r)
        return NO_DISPONIBLE

    usuario = ctypes.create_unicode_buffer(514)
    dominio = ctypes.create_unicode_buffer(338)
    clave = ctypes.create_unicode_buffer(514)
    n_usuario, n_dominio, n_clave = wintypes.DWORD(514), wintypes.DWORD(338), wintypes.DWORD(514)
    try:
        if not credui.CredUnPackAuthenticationBufferW(
                CRED_PACK_PROTECTED_CREDENTIALS, salida, tamano.value, usuario, ctypes.byref(n_usuario),
                dominio, ctypes.byref(n_dominio), clave, ctypes.byref(n_clave)):
            log.warning("No se pudo leer la credencial (¿PIN?): %s", ctypes.get_last_error())
            return INCORRECTA
        nombre, dom = usuario.value, dominio.value or None
        if dom is None and "\\" in nombre:
            dom, nombre = nombre.split("\\", 1)
        intentos = [(nombre, dom)]
        if dom and dom.lower() == "microsoftaccount":
            intentos.append((usuario.value, None))
        for u, d in intentos:
            token = wintypes.HANDLE()
            if advapi.LogonUserW(u, d, clave, LOGON32_LOGON_INTERACTIVE,
                                 LOGON32_PROVIDER_DEFAULT, ctypes.byref(token)):
                try:
                    return OK if _sid_de_token(token.value) == _sid_propio() else INCORRECTA
                finally:
                    _cerrar(token)
        return INCORRECTA
    finally:
        # Borrar todo lo que vino de la ventana, sin convertir la contraseña a texto de Python.
        ctypes.memset(clave, 0, ctypes.sizeof(clave))
        if salida.value:
            ctypes.memset(salida, 0, tamano.value)
            ctypes.windll.ole32.CoTaskMemFree(salida)
