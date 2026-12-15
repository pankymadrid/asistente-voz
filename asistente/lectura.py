# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Lectura básica propia del asistente, para cuando no hay lector de pantalla.

- titulo(): título de la ventana activa.
- donde(): (programa, título) de la ventana activa.
- portapapeles(): el texto copiado.
- seleccion(): el texto marcado en la ventana activa.

En Windows, seleccion() aprieta Control + C y después deja el portapapeles como
estaba (todos sus formatos que se puedan copiar). No lo hace en una consola,
porque ahí Control + C corta el programa que está funcionando.

En Linux (X11) usa la selección PRIMARIA (lo marcado), sin tocar el portapapeles,
con xclip, xsel o wl-paste; y python3-xlib para el título y el programa.
"""

import ctypes
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"

# Ventanas de consola: ahí Control + C no copia, corta el programa.
CLASES_CONSOLA = {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "mintty",
                  "VirtualConsoleClass", "PuTTY"}

# Formatos del portapapeles que son objetos de Windows y no se pueden copiar como datos.
FORMATOS_NO_COPIABLES = {2, 3, 9, 14, 0x80, 0x81, 0x82, 0x83, 0x8E}


class EnConsola(Exception):
    """La ventana activa es una consola: no se puede leer la selección."""


# ------------------------------------------------------------------ Windows


def _ventana_activa():
    return ctypes.windll.user32.GetForegroundWindow()


def _texto_ventana(hwnd):
    user32 = ctypes.windll.user32
    largo = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(largo + 1)
    user32.GetWindowTextW(hwnd, buf, largo + 1)
    return buf.value.strip()


def _clase_ventana(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _ruta_proceso(hwnd):
    from ctypes import wintypes

    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    kernel32 = ctypes.windll.kernel32
    h = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        largo = wintypes.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(largo)):
            return buf.value
    finally:
        kernel32.CloseHandle(h)
    return None


def nombre_programa(ruta):
    """El nombre del programa como lo muestra Windows ("Bloc de notas"), o el del archivo."""
    if not ruta:
        return None
    try:
        import win32api

        idiomas = win32api.GetFileVersionInfo(ruta, "\\VarFileInfo\\Translation")
        for idioma, pagina in idiomas or []:
            descripcion = win32api.GetFileVersionInfo(
                ruta, f"\\StringFileInfo\\{idioma:04x}{pagina:04x}\\FileDescription")
            if descripcion and descripcion.strip():
                return descripcion.strip()
    except Exception:
        pass
    return Path(ruta).stem


def _leer_portapapeles_windows():
    import win32clipboard

    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            break
        except Exception:
            time.sleep(0.05)
    else:
        raise OSError("No pude abrir el portapapeles")
    try:
        if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
            return win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
        return None
    finally:
        win32clipboard.CloseClipboard()


def _abrir_portapapeles():
    import win32clipboard

    for _ in range(20):
        try:
            win32clipboard.OpenClipboard()
            return True
        except Exception:
            time.sleep(0.05)
    return False


def guardar_portapapeles():
    """Copia de todo lo que se puede copiar del portapapeles: {formato: bytes}."""
    import win32clipboard

    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    guardado = {}
    if not _abrir_portapapeles():
        return None
    try:
        formato = 0
        while True:
            formato = win32clipboard.EnumClipboardFormats(formato)
            if not formato:
                break
            if formato in FORMATOS_NO_COPIABLES:
                continue
            try:
                h = win32clipboard.GetClipboardDataHandle(formato)
                p = kernel32.GlobalLock(h)
                if not p:
                    continue
                try:
                    guardado[formato] = ctypes.string_at(p, kernel32.GlobalSize(h))
                finally:
                    kernel32.GlobalUnlock(h)
            except Exception:
                continue
    finally:
        win32clipboard.CloseClipboard()
    return guardado


def restaurar_portapapeles(guardado):
    import win32clipboard

    if guardado is None or not _abrir_portapapeles():
        return
    try:
        win32clipboard.EmptyClipboard()
        for formato, datos in guardado.items():
            try:
                win32clipboard.SetClipboardData(formato, datos)
            except Exception:
                log.debug("No se pudo devolver el formato %s", formato)
    finally:
        win32clipboard.CloseClipboard()


def _apretar_control_c():
    user32 = ctypes.windll.user32
    for vk, banderas in ((0x11, 0), (0x43, 0), (0x43, 2), (0x11, 2)):
        user32.keybd_event(vk, 0, banderas, 0)


def _seleccion_windows():
    from .actuar import esperar_teclas_sueltas

    hwnd = _ventana_activa()
    if _clase_ventana(hwnd) in CLASES_CONSOLA:
        raise EnConsola()
    user32 = ctypes.windll.user32
    guardado = guardar_portapapeles()
    antes = user32.GetClipboardSequenceNumber()
    esperar_teclas_sueltas()
    _apretar_control_c()
    texto = None
    fin = time.time() + 1.5
    while time.time() < fin:
        time.sleep(0.05)
        if user32.GetClipboardSequenceNumber() != antes:
            time.sleep(0.05)  # que el programa termine de copiar
            texto = _leer_portapapeles_windows()
            break
    if user32.GetClipboardSequenceNumber() != antes:
        restaurar_portapapeles(guardado)
    return texto


# ------------------------------------------------------------------ Linux


def _comando(*args):
    if not shutil.which(args[0]):
        return None
    try:
        r = subprocess.run(list(args), capture_output=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", errors="replace")


def _leer_seleccion_linux(primaria):
    nombre = "primary" if primaria else "clipboard"
    if os.environ.get("WAYLAND_DISPLAY"):
        r = _comando("wl-paste", "--no-newline", *(["--primary"] if primaria else []))
        if r is not None:
            return r
    r = _comando("xclip", "-o", "-selection", nombre)
    if r is None:
        r = _comando("xsel", "--primary" if primaria else "--clipboard", "--output")
    return r


_aplicaciones = {}


def _leer_aplicaciones(carpetas=None):
    """0.2.11: {clave en minúsculas: nombre del menú} de los .desktop: por StartupWMClass,
    por el nombre del archivo y por el programa de Exec."""
    import locale

    if carpetas is None:
        carpetas = [Path.home() / ".local/share/applications", Path("/usr/local/share/applications"),
                    Path("/usr/share/applications"), Path("/var/lib/snapd/desktop/applications")]
    idioma = (os.environ.get("LANG") or locale.getlocale()[0] or "es").split(".")[0]
    tabla = {}
    for carpeta in carpetas:
        for archivo in sorted(Path(carpeta).glob("*.desktop")) if Path(carpeta).is_dir() else []:
            datos, dentro = {}, False
            try:
                for linea in archivo.read_text(encoding="utf-8", errors="replace").splitlines():
                    if linea.startswith("["):
                        dentro = linea.strip() == "[Desktop Entry]"
                    elif dentro and "=" in linea:
                        k, v = linea.split("=", 1)
                        datos.setdefault(k.strip(), v.strip())
            except OSError:
                continue
            nombre = (datos.get(f"Name[{idioma}]") or datos.get(f"Name[{idioma.split('_')[0]}]")
                      or datos.get("Name"))
            if not nombre or datos.get("NoDisplay", "").lower() == "true":
                continue
            claves = [datos.get("StartupWMClass", ""), archivo.stem]
            exe = (datos.get("Exec") or "").split()
            if exe:
                claves.append(os.path.basename(exe[0].strip('"')))
            for c in claves:
                if c:
                    tabla.setdefault(c.lower(), nombre)
    return tabla


def nombre_aplicacion_linux(programa, clase, tabla=None):
    """El nombre del programa como sale en el menú ("Terminal de Xfce"), o None."""
    if tabla is None:
        if "tabla" not in _aplicaciones:
            _aplicaciones["tabla"] = _leer_aplicaciones()
        tabla = _aplicaciones["tabla"]
    for clave in (clase, programa):
        if clave and clave.lower() in tabla:
            return tabla[clave.lower()]
    return None


def _ventana_x11():
    """(programa, título) de la ventana activa en X11, o (None, None)."""
    try:
        from Xlib import X, display

        d = display.Display()
        raiz = d.screen().root
        activa = raiz.get_full_property(d.intern_atom("_NET_ACTIVE_WINDOW"), X.AnyPropertyType)
        if not activa or not activa.value or not activa.value[0]:
            return None, None
        ventana = d.create_resource_object("window", activa.value[0])
        nombre = ventana.get_full_property(d.intern_atom("_NET_WM_NAME"), d.intern_atom("UTF8_STRING"))
        titulo = nombre.value.decode("utf-8", errors="replace") if nombre else ventana.get_wm_name()
        programa = None
        pid = ventana.get_full_property(d.intern_atom("_NET_WM_PID"), X.AnyPropertyType)
        if pid and pid.value:
            try:
                programa = Path(f"/proc/{pid.value[0]}/comm").read_text().strip()
            except OSError:
                pass
        clase = None
        try:
            clase = ventana.get_wm_class()
        except Exception:
            pass
        programa = nombre_aplicacion_linux(programa, clase[1] if clase else None) or programa
        if not programa:
            programa = clase[1] if clase else None
        d.close()
        if isinstance(titulo, bytes):
            titulo = titulo.decode("utf-8", errors="replace")
        return programa, (titulo or "").strip()
    except Exception:
        log.exception("No pude leer la ventana activa (X11)")
        return None, None


# ------------------------------------------------------------------ comunes


def titulo():
    if EN_WINDOWS:
        return _texto_ventana(_ventana_activa())
    return _ventana_x11()[1]


def donde():
    """(programa, título) de la ventana activa."""
    if EN_WINDOWS:
        hwnd = _ventana_activa()
        if not hwnd:
            return None, None
        return nombre_programa(_ruta_proceso(hwnd)), _texto_ventana(hwnd)
    return _ventana_x11()


def portapapeles():
    if EN_WINDOWS:
        return _leer_portapapeles_windows()
    return _leer_seleccion_linux(primaria=False)


def seleccion():
    """El texto marcado en la ventana activa, o None si no hay nada marcado."""
    if EN_WINDOWS:
        return _seleccion_windows()
    return _leer_seleccion_linux(primaria=True)
