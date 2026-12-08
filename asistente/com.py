# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Llamadas COM de Windows con ctypes, sin librerías extra (nuevo en 0.2.6).

Se usa para UI Automation (saber si el foco está en una casilla de texto) y para
el sonido de Windows (Core Audio: salida, volumen y micrófonos). Estas interfaces
no se pueden usar con pywin32 porque no son IDispatch.

Cada método se llama por su número en la tabla de la interfaz (vtable), tal
como está declarada en los archivos de Windows (UIAutomationClient.h,
mmdeviceapi.h, endpointvolume.h).
"""

import ctypes
import sys
from ctypes import wintypes

CLSCTX_ALL = 0x17
COINIT_APARTMENTTHREADED = 0x2

# Tipos de VARIANT / PROPVARIANT que se usan.
VT_EMPTY, VT_I4, VT_BSTR, VT_BOOL, VT_LPWSTR = 0, 3, 8, 11, 31


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]


def guid(texto):
    g = GUID()
    ctypes.oledll.ole32.CLSIDFromString(texto, ctypes.byref(g))
    return g


class _Datos(ctypes.Union):
    _fields_ = [("llVal", ctypes.c_longlong), ("lVal", ctypes.c_long), ("boolVal", ctypes.c_short),
                ("dblVal", ctypes.c_double), ("puntero", ctypes.c_void_p),
                ("relleno", ctypes.c_void_p * 2)]  # 16 bytes en 64 bits, como VARIANT


class VARIANT(ctypes.Structure):
    """VARIANT y PROPVARIANT tienen la misma forma: tipo, tres reservados y los datos."""
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                ("r3", ctypes.c_ushort), ("datos", _Datos)]

    def valor(self):
        if self.vt == VT_BOOL:
            return self.datos.boolVal != 0
        if self.vt == VT_I4:
            return self.datos.lVal
        if self.vt in (VT_BSTR, VT_LPWSTR):
            return ctypes.wstring_at(self.datos.puntero) if self.datos.puntero else ""
        return None


def inicializar():
    """Prepara COM en el hilo actual (se puede llamar varias veces)."""
    if sys.platform == "win32":
        ctypes.windll.ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)


class Interfaz:
    """Un puntero a una interfaz COM: se llama a sus métodos por número."""

    def __init__(self, puntero):
        self.p = ctypes.c_void_p(puntero) if not isinstance(puntero, ctypes.c_void_p) else puntero

    def __bool__(self):
        return bool(self.p.value)

    def metodo(self, indice, *tipos):
        tabla = ctypes.cast(self.p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        prototipo = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *tipos)
        funcion = prototipo(tabla[indice])
        return lambda *args: funcion(self.p, *args)

    def obtener(self, indice, *tipos_y_args):
        """Llama un método cuyo último parámetro devuelve otra interfaz."""
        tipos = [t for t, _ in tipos_y_args] + [ctypes.POINTER(ctypes.c_void_p)]
        salida = ctypes.c_void_p()
        self.metodo(indice, *tipos)(*[a for _, a in tipos_y_args], ctypes.byref(salida))
        return Interfaz(salida)

    def soltar(self):
        if self.p.value:
            self.metodo(2)()  # IUnknown::Release
            self.p = ctypes.c_void_p()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.soltar()


def crear(clsid, iid):
    p = ctypes.c_void_p()
    ctypes.oledll.ole32.CoCreateInstance(ctypes.byref(guid(clsid)), None, CLSCTX_ALL,
                                         ctypes.byref(guid(iid)), ctypes.byref(p))
    return Interfaz(p)


def limpiar_variant(v):
    ctypes.windll.oleaut32.VariantClear(ctypes.byref(v))


def limpiar_propvariant(v):
    ctypes.windll.ole32.PropVariantClear(ctypes.byref(v))
