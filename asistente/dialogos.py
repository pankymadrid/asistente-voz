# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.10: aceptar o cancelar diálogos y hacer clic en botones.

Órdenes: "acepta", "sí", "no", "cancela", "cierra el diálogo", "haz clic en
[nombre]" y "qué botones hay". Se busca SOLO en la ventana del frente y SOLO
cuando se da la orden (nada queda vigilando en segundo plano).

- Windows: UI Automation (los botones y enlaces de la ventana, también los de
  las páginas web en Brave, Chrome, Firefox y Edge), con ctypes.
- Linux: AT-SPI (pyatspi), sin probar todavía.

Seguridad: si el botón (o el mensaje del diálogo) habla de pagar, comprar,
borrar, enviar, aceptar términos o permisos de administrador, Kuruf NO lo
aprieta sin preguntar antes en voz alta y esperar Control derecho + Enter.
Nunca escribe contraseñas: solo aprieta botones. Las tareas complejas en
páginas web quedan para Kuruf Agent.
"""

import ctypes
import logging
import os
import re
import sys
from dataclasses import dataclass

from .entender import normalizar

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"

# UI Automation (UIAutomationClient.h): números de la tabla de cada interfaz.
CLSID_CUIAUTOMATION = "{FF48DBA4-60EF-4201-AA87-54103EEF594E}"
IID_IUIAUTOMATION = "{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}"
IID_INVOKE = "{FB377FBE-8EA6-46D5-9C73-6499642D3059}"
IID_LEGACY = "{828055AD-355B-4435-86D5-3B51C14A9B1B}"
ELEMENT_FROM_HANDLE = 6
CREATE_PROPERTY_CONDITION = 23
CREATE_OR_CONDITION = 28
FIND_ALL = 6
GET_CURRENT_PROPERTY_VALUE = 10
GET_CURRENT_PATTERN_AS = 14
TREE_SCOPE_DESCENDANTS = 4
PROP_CONTROL_TYPE = 30003
PROP_NAME = 30005
PROP_IS_ENABLED = 30010
PROP_IS_OFFSCREEN = 30022
PATRON_INVOKE = 10000
PATRON_LEGACY = 10018
BOTON, ENLACE, BOTON_DIVIDIDO, TEXTO = 50000, 50005, 50031, 50020
MAXIMO_ELEMENTOS = 600  # páginas muy grandes: se revisan los primeros

NAVEGADORES = {"brave.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "vivaldi.exe",
               "brave", "chrome", "chromium", "firefox", "firefox-esr", "msedge", "opera", "vivaldi"}
# Lo que no forma parte de Kuruf ni de la ventana que se quiere (al buscar la ventana de atrás).
PROPIOS = {"nvda.exe", "textinputhost.exe"}

# Qué botones sirven para cada orden, en orden de preferencia (normalizados).
SINONIMOS = {
    "aceptar": ["aceptar", "ok", "de acuerdo", "si", "yes", "continuar", "continue", "listo", "entendido"],
    "si": ["si", "yes", "aceptar", "ok"],
    "no": ["no", "no guardar", "dont save", "don t save"],
    "cancelar": ["cancelar", "cancel"],
    "cerrar": ["cerrar", "close", "cancelar", "cancel", "aceptar", "ok"],
}

# Palabras que hacen preguntar antes de apretar (normalizadas, se buscan como palabras).
PELIGROSAS = [
    "pagar", "pago", "paga", "pague", "comprar", "compra", "compre", "finalizar compra", "realizar pedido",
    "confirmar pedido", "pay", "payment", "buy", "purchase", "checkout", "place order", "order now",
    "borrar", "borra", "eliminar", "elimina", "suprimir", "vaciar", "formatear", "desinstalar",
    "delete", "remove", "erase", "empty", "format", "uninstall",
    "enviar", "envia", "envie", "send", "submit", "publicar", "post", "transferir", "transfer",
    "terminos", "condiciones", "acepto", "acuerdo de licencia", "licencia", "terms", "conditions",
    "i agree", "agree", "license",
    "administrador", "administrator", "admin", "control de cuentas", "elevar",
]


def es_peligroso(*textos):
    """La palabra peligrosa que aparece en los textos (o None)."""
    junto = " " + " ".join(normalizar(t or "") for t in textos) + " "
    for palabra in PELIGROSAS:
        if f" {palabra} " in junto:
            return palabra
    return None


@dataclass
class Boton:
    nombre: str
    tipo: str            # "boton" o "enlace"
    visible: bool = True
    elemento: object = None  # Windows: com.Interfaz; Linux: objeto de AT-SPI

    def soltar(self):
        if EN_WINDOWS and self.elemento is not None:
            self.elemento.soltar()
        self.elemento = None


def elegir(botones, pedido):
    """Los botones que calzan con lo pedido: primero los de nombre igual; si no hay, los que
    empiezan así; si no, los que lo contienen. Lista (puede tener varios)."""
    buscado = normalizar(pedido)
    if not buscado:
        return []
    for regla in (lambda n: n == buscado, lambda n: n.startswith(buscado + " "),
                  lambda n: f" {buscado} " in f" {n} "):
        calzan = [b for b in botones if regla(normalizar(b.nombre))]
        if calzan:
            return calzan
    return []


def elegir_por_sinonimo(botones, orden):
    """Para "acepta", "sí", "no", "cancela" o "cierra el diálogo": el primer botón que calce,
    según el orden de preferencia. Lista (vacía si no hay)."""
    for nombre in SINONIMOS[orden]:
        calzan = [b for b in botones if normalizar(b.nombre) == nombre]
        if calzan:
            return calzan
    return []


# ================================================================ la ventana del frente

def _user32():
    return ctypes.windll.user32


def nombre_programa(hwnd):
    """Nombre del .exe de una ventana ('brave.exe'), en minúsculas."""
    from ctypes import wintypes

    pid = wintypes.DWORD()
    _user32().GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    from .atenuar import _nombre_proceso

    return os.path.basename(_nombre_proceso(pid.value)).lower(), pid.value


def titulo(hwnd):
    h = ctypes.c_void_p(hwnd)
    largo = _user32().GetWindowTextLengthW(h)
    buf = ctypes.create_unicode_buffer(largo + 1)
    _user32().GetWindowTextW(h, buf, largo + 1)
    return buf.value


def ventana_objetivo():
    """La ventana del frente. Si es de Kuruf (por ejemplo la consola), la que está justo
    detrás: la primera visible, con título y que no sea de herramientas ni de NVDA."""
    if not EN_WINDOWS:
        return None
    u = _user32()
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindow.restype = ctypes.c_void_p
    u.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    hwnd = u.GetForegroundWindow()
    propio = os.getpid()
    revisadas = 0
    while hwnd and revisadas < 400:
        revisadas += 1
        exe, pid = nombre_programa(hwnd)
        estilo_ex = u.GetWindowLongW(ctypes.c_void_p(hwnd), -20)  # GWL_EXSTYLE
        if (pid != propio and exe not in PROPIOS and u.IsWindowVisible(ctypes.c_void_p(hwnd))
                and titulo(hwnd) and not estilo_ex & 0x80):  # WS_EX_TOOLWINDOW
            return hwnd
        hwnd = u.GetWindow(ctypes.c_void_p(hwnd), 2)  # GW_HWNDNEXT
    return None


# ================================================================ Windows: UI Automation

def _uia():
    from . import com

    com.inicializar()
    return com.crear(CLSID_CUIAUTOMATION, IID_IUIAUTOMATION)


def _propiedad(elemento, numero):
    from . import com

    v = com.VARIANT()
    elemento.metodo(GET_CURRENT_PROPERTY_VALUE, ctypes.c_int, ctypes.POINTER(com.VARIANT))(
        numero, ctypes.byref(v))
    try:
        return v.valor()
    finally:
        com.limpiar_variant(v)


def _condicion_tipo(uia, tipo):
    from . import com

    v = com.VARIANT()
    v.vt = com.VT_I4
    v.datos.lVal = tipo
    return uia.obtener(CREATE_PROPERTY_CONDITION, (ctypes.c_int, PROP_CONTROL_TYPE), (com.VARIANT, v))


def _o(uia, a, b):
    return uia.obtener(CREATE_OR_CONDITION, (ctypes.c_void_p, a.p), (ctypes.c_void_p, b.p))


def _buscar_windows(hwnd, tipos):
    """[(elemento, nombre, tipo de control, visible)] de los controles de esos tipos."""
    resultado = []
    with _uia() as uia:
        with uia.obtener(ELEMENT_FROM_HANDLE, (ctypes.c_void_p, hwnd)) as raiz:
            if not raiz:
                return []
            condiciones = [_condicion_tipo(uia, t) for t in tipos]
            condicion = condiciones[0]
            extra = []
            for c in condiciones[1:]:
                nueva = _o(uia, condicion, c)
                extra.append(nueva)
                condicion = nueva
            try:
                with raiz.obtener(FIND_ALL, (ctypes.c_int, TREE_SCOPE_DESCENDANTS),
                                  (ctypes.c_void_p, condicion.p)) as arreglo:
                    if not arreglo:
                        return []
                    cuantos = ctypes.c_int()
                    arreglo.metodo(3, ctypes.POINTER(ctypes.c_int))(ctypes.byref(cuantos))
                    for i in range(min(cuantos.value, MAXIMO_ELEMENTOS)):
                        elemento = arreglo.obtener(4, (ctypes.c_int, i))
                        try:
                            nombre = (_propiedad(elemento, PROP_NAME) or "").strip()
                            tipo = _propiedad(elemento, PROP_CONTROL_TYPE)
                            habilitado = _propiedad(elemento, PROP_IS_ENABLED)
                            fuera = _propiedad(elemento, PROP_IS_OFFSCREEN)
                        except OSError:
                            elemento.soltar()
                            continue
                        if not nombre or habilitado is False:
                            elemento.soltar()
                            continue
                        resultado.append((elemento, nombre, tipo, not fuera))
            finally:
                for c in condiciones + extra:
                    c.soltar()
    return resultado


def botones_windows(hwnd):
    botones = []
    for elemento, nombre, tipo, visible in _buscar_windows(hwnd, (BOTON, BOTON_DIVIDIDO, ENLACE)):
        if normalizar(nombre) in BARRA_DE_TITULO:  # minimizar y maximizar no se leen ni se aprietan
            elemento.soltar()
            continue
        botones.append(Boton(nombre, "enlace" if tipo == ENLACE else "boton", visible, elemento))
    return botones


BARRA_DE_TITULO = {"minimizar", "maximizar", "restaurar", "minimize", "maximize", "restore"}


def textos_windows(hwnd, maximo=40):
    """Los textos de un diálogo (el mensaje), para saber si pregunta por algo delicado."""
    textos = []
    for elemento, nombre, _, _ in _buscar_windows(hwnd, (TEXTO,))[:maximo]:
        textos.append(nombre)
        elemento.soltar()
    return textos


def invocar_windows(boton):
    """Aprieta el botón (patrón Invoke; si no tiene, la acción por defecto de MSAA)."""
    from . import com

    for patron, iid, indice in ((PATRON_INVOKE, IID_INVOKE, 3), (PATRON_LEGACY, IID_LEGACY, 4)):
        p = ctypes.c_void_p()
        try:
            boton.elemento.metodo(GET_CURRENT_PATTERN_AS, ctypes.c_int, ctypes.POINTER(com.GUID),
                                  ctypes.POINTER(ctypes.c_void_p))(patron, ctypes.byref(com.guid(iid)),
                                                                   ctypes.byref(p))
        except OSError:
            continue
        if not p.value:
            continue
        with com.Interfaz(p) as interfaz:
            interfaz.metodo(indice)()  # Invoke / DoDefaultAction
            return True
    return False


# ================================================================ Linux: AT-SPI (sin probar)

def _ventana_activa_linux():
    import pyatspi

    for app in pyatspi.Registry.getDesktop(0):
        if app is None:
            continue
        for ventana in app:
            if ventana is not None and ventana.getState().contains(pyatspi.STATE_ACTIVE):
                return ventana
    return None


def botones_linux():
    import pyatspi

    ventana = _ventana_activa_linux()
    if ventana is None:
        return [], "", ""
    roles = {pyatspi.ROLE_PUSH_BUTTON: "boton", pyatspi.ROLE_TOGGLE_BUTTON: "boton",
             pyatspi.ROLE_LINK: "enlace"}
    botones, textos, pendientes, revisados = [], [], [ventana], 0
    while pendientes and revisados < 5000:
        obj = pendientes.pop(0)
        revisados += 1
        rol = obj.getRole()
        estado = obj.getState()
        if rol in roles and obj.name and estado.contains(pyatspi.STATE_SENSITIVE):
            botones.append(Boton(obj.name, roles[rol], estado.contains(pyatspi.STATE_SHOWING), obj))
        elif rol == pyatspi.ROLE_LABEL and obj.name and len(textos) < 40:
            textos.append(obj.name)
        pendientes.extend(h for h in obj if h is not None)
    app = ventana.getApplication()
    return botones, ventana.name or "", (app.name if app else "") + " " + " ".join(textos)


def invocar_linux(boton):
    accion = boton.elemento.queryAction()
    if accion.nActions < 1:
        return False
    return bool(accion.doAction(0))


# ================================================================ lo que usan las órdenes

@dataclass
class Ventana:
    hwnd: object
    titulo: str
    programa: str
    navegador: bool
    botones: list
    texto: str = ""   # mensaje del diálogo (no en navegadores: la página puede ser enorme)

    def soltar(self):
        for b in self.botones:
            b.soltar()


def leer_ventana():
    """La ventana del frente con sus botones y enlaces. None si no hay ninguna.
    Quien la usa debe llamar a soltar()."""
    if EN_WINDOWS:
        hwnd = ventana_objetivo()
        if hwnd is None:
            return None
        programa, _ = nombre_programa(hwnd)
        navegador = programa in NAVEGADORES
        botones = botones_windows(hwnd)
        texto = "" if navegador else " ".join(textos_windows(hwnd))
        return Ventana(hwnd, titulo(hwnd), programa, navegador, botones, texto)
    try:
        botones, nombre, texto = botones_linux()
    except ImportError:
        raise NoDisponible("pyatspi") from None
    programa = texto.split(" ", 1)[0].lower()
    navegador = programa in NAVEGADORES
    return Ventana(None, nombre, programa, navegador, botones, "" if navegador else texto)


def invocar(boton):
    return invocar_windows(boton) if EN_WINDOWS else invocar_linux(boton)


def sigue_al_frente(ventana):
    """True si la ventana sigue siendo la del frente (para no apretar en otra)."""
    if not EN_WINDOWS or ventana.hwnd is None:
        return True
    return ventana_objetivo() == ventana.hwnd


class NoDisponible(Exception):
    pass


def numero_pedido(texto):
    """'el 2', 'número 3', 'la tercera' -> número; o None si no es solo un número."""
    from .nombres_dispositivos import NUMEROS

    palabras = [p for p in normalizar(texto).split() if p not in ("el", "la", "numero", "number", "boton",
                                                                     "enlace", "the", "button", "link")]
    if len(palabras) != 1:
        return None
    p = palabras[0]
    if re.fullmatch(r"\d+", p):
        return int(p)
    return NUMEROS.get(p)
