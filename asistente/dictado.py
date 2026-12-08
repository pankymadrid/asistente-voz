# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Dictar en casillas de texto (nuevo en 0.2.6).

Control derecho + Barra espaciadora: mientras se mantiene apretado, Kuruf
escucha; al soltar, escribe lo dictado en la casilla que tiene el foco (con la
misma confirmación del dictado de siempre, o sin confirmar si se eligió así en
la configuración).

- foco_editable(): True si el foco está en una casilla donde se puede escribir,
  False si no, None si no se puede saber (entonces se deja intentar).
  Windows: UI Automation (tipo de control, patrón de valor y si es de solo
  lectura), y como respaldo el cursor de texto del sistema (GetGUIThreadInfo).
  Linux: AT-SPI (estado EDITABLE del objeto con foco), si está pyatspi.
- convertir(): las órdenes de dictado "punto", "coma", "nueva línea",
  "nuevo párrafo", "punto y coma", "dos puntos" y "borra la última palabra".
- escribir(): escribe las piezas en la ventana activa.
"""

import ctypes
import logging
import shutil
import subprocess
import sys
import time

from .entender import normalizar

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"

# UI Automation (UIAutomationClient.h).
CLSID_CUIAUTOMATION = "{FF48DBA4-60EF-4201-AA87-54103EEF594E}"
IID_IUIAUTOMATION = "{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}"
GET_FOCUSED_ELEMENT = 8          # IUIAutomation::GetFocusedElement
GET_CURRENT_PROPERTY_VALUE = 10  # IUIAutomationElement::GetCurrentPropertyValue
PROP_CONTROL_TYPE = 30003
PROP_IS_ENABLED = 30010
PROP_CLASS_NAME = 30012
PROP_IS_VALUE_PATTERN = 30043
PROP_VALUE_READ_ONLY = 30046
CONTROL_EDIT = 50004
CONTROL_DOCUMENT = 50030
CONTROL_COMBOBOX = 50003

# Órdenes de dictado: frase normalizada -> texto que se escribe. Las más largas primero.
SIGNOS = [
    ("punto y aparte", ".\n"),
    ("punto y seguido", "."),
    ("punto y coma", ";"),
    ("nueva linea", "\n"),
    ("nuevo parrafo", "\n\n"),
    ("dos puntos", ":"),
    ("punto", "."),
    ("coma", ","),
]
BORRAR_PALABRA = ("borra la ultima palabra", "borrar la ultima palabra", "borra ultima palabra")
SIGNOS_EN = [("new paragraph", "\n\n"), ("new line", "\n"), ("full stop", "."), ("period", "."),
             ("comma", ","), ("colon", ":"), ("semicolon", ";")]
BORRAR_PALABRA_EN = ("delete the last word", "delete last word")


# ------------------------------------------------------------------ convertir lo dictado

def convertir(texto, idioma="es"):
    """Lo dictado -> lista de piezas: ("texto", "Hola, mundo.") o ("borrar_palabra", 1).

    Los signos se pegan a la palabra anterior. Después de un punto o de una línea
    nueva, la palabra siguiente empieza con mayúscula.
    """
    signos = SIGNOS_EN if idioma == "en" else SIGNOS
    borrar = BORRAR_PALABRA_EN if idioma == "en" else BORRAR_PALABRA
    palabras = (texto or "").split()
    normales = [normalizar(p) for p in palabras]
    piezas = []
    actual = ""          # texto que se va armando
    mayuscula = False    # la próxima palabra va con mayúscula
    i = 0
    while i < len(palabras):
        # "borra la última palabra"
        hecho = False
        for frase in borrar:
            n = len(frase.split())
            if " ".join(normales[i:i + n]) == frase:
                if actual.strip():
                    actual = _quitar_ultima_palabra(actual)
                else:
                    if actual:
                        piezas.append(("texto", actual))
                        actual = ""
                    if piezas and piezas[-1][0] == "borrar_palabra":
                        piezas[-1] = ("borrar_palabra", piezas[-1][1] + 1)
                    else:
                        piezas.append(("borrar_palabra", 1))
                i += n
                hecho = True
                break
        if hecho:
            continue
        # Signos y líneas nuevas.
        for frase, signo in signos:
            n = len(frase.split())
            if " ".join(normales[i:i + n]) == frase:
                actual = actual.rstrip(" ") + signo
                if "." in signo or "\n" in signo:
                    mayuscula = True
                i += n
                hecho = True
                break
        if hecho:
            continue
        palabra = palabras[i]
        if mayuscula:
            palabra = palabra[:1].upper() + palabra[1:]
            mayuscula = False
        if actual and not actual.endswith("\n"):
            actual += " "
        actual += palabra
        i += 1
    if actual:
        piezas.append(("texto", actual))
    return piezas


def _quitar_ultima_palabra(texto):
    sin_espacios = texto.rstrip()
    corte = max(sin_espacios.rfind(" "), sin_espacios.rfind("\n"))
    return sin_espacios[:corte + 1].rstrip(" ") if corte >= 0 else ""


def describir(piezas, idioma="es"):
    """Frase para leer lo que se va a escribir (la confirmación)."""
    partes = []
    for tipo, dato in piezas:
        if tipo == "texto":
            partes.append(dato.replace("\n", " (nueva línea) " if idioma != "en" else " (new line) ").strip())
        elif idioma == "en":
            partes.append("delete the last word" if dato == 1 else f"delete the last {dato} words")
        else:
            partes.append("borrar la última palabra" if dato == 1 else f"borrar las últimas {dato} palabras")
    return ", ".join(p for p in partes if p)


# ------------------------------------------------------------------ ¿se puede escribir aquí?

def foco_editable():
    """True, False o None (no se sabe)."""
    try:
        if EN_WINDOWS:
            return _foco_editable_windows()
        return _foco_editable_linux()
    except Exception:
        log.exception("No se pudo saber si el foco está en una casilla de texto")
        return None


def _hay_cursor_de_texto():
    """True si la ventana activa muestra un cursor de texto del sistema (Bloc de notas, Word...)."""
    from ctypes import wintypes

    class GUITHREADINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD), ("hwndActive", wintypes.HWND),
                    ("hwndFocus", wintypes.HWND), ("hwndCapture", wintypes.HWND),
                    ("hwndMenuOwner", wintypes.HWND), ("hwndMoveSize", wintypes.HWND),
                    ("hwndCaret", wintypes.HWND), ("rcCaret", wintypes.RECT)]

    info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
    hilo = ctypes.windll.user32.GetWindowThreadProcessId(ctypes.windll.user32.GetForegroundWindow(), None)
    if not ctypes.windll.user32.GetGUIThreadInfo(hilo, ctypes.byref(info)):
        return False
    return bool(info.hwndCaret)


def propiedades_foco():
    """(tipo de control, habilitado, tiene patrón de valor, solo lectura, clase) del foco (UIA)."""
    from . import com

    com.inicializar()
    with com.crear(CLSID_CUIAUTOMATION, IID_IUIAUTOMATION) as uia:
        with uia.obtener(GET_FOCUSED_ELEMENT) as elemento:
            if not elemento:
                return None

            def prop(numero):
                v = com.VARIANT()
                elemento.metodo(GET_CURRENT_PROPERTY_VALUE, ctypes.c_int, ctypes.POINTER(com.VARIANT))(
                    numero, ctypes.byref(v))
                try:
                    return v.valor()
                finally:
                    com.limpiar_variant(v)

            return (prop(PROP_CONTROL_TYPE), prop(PROP_IS_ENABLED), prop(PROP_IS_VALUE_PATTERN),
                    prop(PROP_VALUE_READ_ONLY), prop(PROP_CLASS_NAME))


def decidir(props, hay_cursor):
    """La regla, separada para poder probarla: ¿el control acepta texto?"""
    if props is None:
        return True if hay_cursor else None
    tipo, habilitado, con_valor, solo_lectura, _clase = props
    if habilitado is False:
        return False
    if tipo == CONTROL_EDIT:
        return not (con_valor and solo_lectura)
    if tipo == CONTROL_COMBOBOX:
        return bool(con_valor) and not solo_lectura
    if tipo == CONTROL_DOCUMENT:
        if con_valor:
            return not solo_lectura
        return bool(hay_cursor)  # Word y WordPad: documento con cursor de texto
    return False


def _foco_editable_windows():
    try:
        props = propiedades_foco()
    except OSError:
        log.exception("UI Automation no respondió")
        props = None
    resultado = decidir(props, _hay_cursor_de_texto())
    log.info("Foco: %s -> editable=%s", props, resultado)
    return resultado


def _foco_editable_linux():
    """AT-SPI: busca el objeto con foco en la ventana activa y mira si es EDITABLE."""
    try:
        import pyatspi
    except ImportError:
        return None
    escritorio = pyatspi.Registry.getDesktop(0)
    revisados = 0
    for app in escritorio:
        if app is None:
            continue
        for ventana in app:
            if ventana is None or not ventana.getState().contains(pyatspi.STATE_ACTIVE):
                continue
            pendientes = [ventana]
            while pendientes and revisados < 5000:
                obj = pendientes.pop()
                revisados += 1
                estado = obj.getState()
                if estado.contains(pyatspi.STATE_FOCUSED):
                    return estado.contains(pyatspi.STATE_EDITABLE)
                pendientes.extend(h for h in obj if h is not None)
    return None


# ------------------------------------------------------------------ escribir

def ventana_activa():
    if EN_WINDOWS:
        return ctypes.windll.user32.GetForegroundWindow()
    return None


def _teclas(*secuencia):
    """Envía teclas virtuales: (código, soltar) en orden."""
    for vk, soltar in secuencia:
        ctypes.windll.user32.keybd_event(vk, 0, 2 if soltar else 0, 0)


def escribir(piezas):
    """Escribe las piezas en la ventana activa."""
    from .actuar import esperar_teclas_sueltas, escribir_texto

    esperar_teclas_sueltas()
    for tipo, dato in piezas:
        if tipo == "borrar_palabra":
            for _ in range(dato):
                _borrar_palabra()
            continue
        lineas = dato.split("\n")
        for i, linea in enumerate(lineas):
            if i:
                _enter()
            if linea:
                if EN_WINDOWS:
                    escribir_texto(linea)
                else:
                    _escribir_linux(linea)


def _enter():
    if EN_WINDOWS:
        _teclas((0x0D, False), (0x0D, True))
    elif shutil.which("xdotool"):
        subprocess.run(["xdotool", "key", "Return"], timeout=5)


def _borrar_palabra():
    """Marca la palabra anterior (Control + Shift + Flecha izquierda) y la borra (Suprimir)."""
    if EN_WINDOWS:
        _teclas((0x11, False), (0x10, False), (0x25, False), (0x25, True), (0x10, True), (0x11, True))
        time.sleep(0.02)
        _teclas((0x2E, False), (0x2E, True))
    elif shutil.which("xdotool"):
        subprocess.run(["xdotool", "key", "ctrl+BackSpace"], timeout=5)


def _escribir_linux(texto):
    if shutil.which("xdotool"):
        subprocess.run(["xdotool", "type", "--delay", "5", "--", texto], timeout=60)
    else:
        log.warning("Falta xdotool para escribir en Linux")
