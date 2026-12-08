# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.8: descripción breve de cada opción de las ventanas.

- Con NVDA (u otro lector): la descripción se pone como "descripción accesible"
  del control, con la anotación dinámica de Windows (IAccPropServices). NVDA la
  lee después del nombre y el estado: "Inicio automático, casilla marcada. Abre
  Kuruf al encender el computador."
- Sin lector de pantalla: Kuruf dice el nombre y la descripción al llegar a cada
  opción con Tab (se puede apagar en la configuración).

Los textos están en textos_es.ini y textos_en.ini, con claves "desc.<nombre>".
"""

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

OBJID_CLIENT = 0xFFFFFFFC
CHILDID_SELF = 0


class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def de_texto(cls, texto):
        import uuid

        u = uuid.UUID(texto)
        g = cls()
        g.Data1, g.Data2, g.Data3 = u.fields[0], u.fields[1], u.fields[2]
        for i, b in enumerate(u.bytes[8:]):
            g.Data4[i] = b
        return g


CLSID_ACCPROPSERVICES = "b5f8350b-0548-48b1-a6ee-88bd00b4a5e7"
IID_IACCPROPSERVICES = "6e26e776-04f0-495d-80e4-3330352e3169"
PROPID_ACC_DESCRIPTION = "4d48dfe4-bd3f-491f-a648-492d6f20c588"

_servicio = None


def _acc_prop_services():
    """Puntero a IAccPropServices (se crea una vez). None si no se pudo."""
    global _servicio
    if _servicio is not None or sys.platform != "win32":
        return _servicio or None
    try:
        ole32 = ctypes.oledll.ole32
        ole32.CoInitialize(None)
        puntero = ctypes.c_void_p()
        ole32.CoCreateInstance(ctypes.byref(GUID.de_texto(CLSID_ACCPROPSERVICES)), None, 1,  # INPROC
                               ctypes.byref(GUID.de_texto(IID_IACCPROPSERVICES)), ctypes.byref(puntero))
        _servicio = puntero
    except OSError:
        log.exception("No se pudo crear IAccPropServices")
        _servicio = False
    return _servicio or None


# HRESULT SetHwndPropStr(HWND, DWORD idObject, DWORD idChild, MSAAPROPID idProp, LPCWSTR)
_SetHwndPropStr = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32,
                                     ctypes.c_uint32, GUID, ctypes.c_wchar_p) \
    if sys.platform == "win32" else None


def poner_descripcion_accesible(hwnd, texto):
    """Pone la descripción accesible (accDescription) de una ventana de Windows."""
    servicio = _acc_prop_services()
    if servicio is None or not hwnd:
        return False
    try:
        tabla = ctypes.cast(servicio, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        funcion = _SetHwndPropStr(tabla[7])  # IUnknown (3) + SetPropValue, SetPropServer, ClearProps, SetHwndProp
        r = funcion(servicio, ctypes.c_void_p(hwnd), OBJID_CLIENT, CHILDID_SELF,
                    GUID.de_texto(PROPID_ACC_DESCRIPTION), texto)
        return r == 0
    except Exception:
        log.exception("No se pudo poner la descripción accesible")
        return False


def describir(control, texto):
    """Guarda la descripción en el control y la deja lista para NVDA."""
    if not texto:
        return
    control.descripcion_kuruf = texto
    try:
        control.SetHelpText(texto)
    except Exception:
        pass
    try:
        poner_descripcion_accesible(control.GetHandle(), texto)
    except Exception:
        log.exception("No se pudo describir el control")


def describir_clave(control, clave):
    """Igual que describir(), con el texto 'desc.<clave>' del idioma actual."""
    from .textos import t

    texto = t(f"desc.{clave}", "")
    describir(control, texto)
    return texto


def _nombre_del_control(control):
    import wx

    try:
        nombre = control.GetLabel() if not isinstance(control, (wx.Choice, wx.TextCtrl)) else ""
    except Exception:
        nombre = ""
    nombre = nombre.replace("&", "")
    if isinstance(control, wx.CheckBox):
        from .textos import t

        estado = t("desc.marcada") if control.GetValue() else t("desc.sin_marcar")
        nombre = f"{nombre}, {estado}"
    elif isinstance(control, wx.Choice):
        nombre = control.GetStringSelection()
    return nombre


def decir_al_enfocar(ventana, decir, activo):
    """Sin lector de pantalla: al llegar a una opción con Tab, Kuruf dice su nombre y su
    descripción. 'activo' es una función que dice si hay que hacerlo ahora."""
    import wx

    def al_enfocar(evento):
        evento.Skip()
        try:
            if not activo():
                return
            control = wx.Window.FindFocus()
            texto = getattr(control, "descripcion_kuruf", "") if control else ""
            if texto:
                nombre = _nombre_del_control(control)
                decir(f"{nombre}. {texto}" if nombre else texto)
        except Exception:
            log.exception("No se pudo decir la descripción")

    ventana.Bind(wx.EVT_CHILD_FOCUS, al_enfocar)


def hay_que_decirlas(config):
    """True si Kuruf debe decir las descripciones: está activado y no hay lector."""
    try:
        if not config.get("general", "decir_descripciones"):
            return False
    except KeyError:
        return False
    from . import lectores

    return not lectores.lector_activo()
