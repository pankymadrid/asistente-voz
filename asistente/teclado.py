# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Teclado: la tecla del asistente (Control derecho por defecto).

- Un toque: calla al asistente.
- Doble toque, manteniendo apretado el segundo: escucha mientras está apretada.
- Tecla + Enter: confirma (solo cuando el asistente está preguntando algo).
- Tecla + Escape: cancela (solo cuando el asistente está preguntando algo).
- Tecla + Shift + Q: cierra el asistente.
- Atajos de la versión 0.2.3 (ver atajos.py): Tecla + F11, F12, Insert (o
  Bloq Mayús), R y Escape. Se cambian en la configuración.
- Tecla + Barra espaciadora (0.2.6): dictar en la casilla con foco. Mientras
  se mantienen apretadas escucha; al soltar una de las dos, escribe. Escape,
  mientras se dicta, cancela.

La tecla nunca se bloquea: NVDA sigue recibiendo Control y se calla, así el
micrófono no escucha a NVDA. Solo se bloquean Enter, Escape, Q y las teclas de
los atajos cuando forman parte de un atajo del asistente.

En Windows se usa un gancho de teclado de bajo nivel (WH_KEYBOARD_LL), como NVDA.

0.2.9: el gancho responde muy rápido (solo anota la acción en la cola del núcleo;
el trabajo se hace en otro hilo). Windows quita en silencio los ganchos que
tardan demasiado; por eso se vuelve a instalar cada minuto, sin dejar ningún
momento sin gancho. Al recibir un atajo, Kuruf pasa su permiso de poner
ventanas adelante (ver foco.py). Si el programa del frente corre como
administrador, Windows no le entrega sus teclas a un programa normal: ahí los
atajos de Kuruf no llegan (se explica en la ayuda).
"""

import ctypes
import logging
import sys
import threading

from . import foco

log = logging.getLogger(__name__)

VK_TECLAS = {"control_derecho": 0xA3, "control_izquierdo": 0xA2}
VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
VK_Q = 0x51
VK_SHIFTS = (0xA0, 0xA1, 0x10)
REINSTALAR_GANCHO_MS = 60000  # 0.2.9: por si Windows quitó el gancho
MAX_TOQUE_MS = 350  # un toque más largo que esto no cuenta como toque
# 0.2.8: atajos que solo existen sin lector de pantalla (con NVDA se usan los de NVDA,
# así que la tecla sigue de largo al programa).
ATAJOS_SIN_LECTOR = {"atajo_leer_dictado"}
# 0.2.9: atajos que con Shift hacen lo contrario (micrófono y salida anteriores).
ATAJOS_CON_SHIFT = {"atajo_microfono", "atajo_salida"}


class Detector:
    """Lógica de la tecla, sin nada de Windows (así se puede probar).

    evento() recibe cada tecla y devuelve (lista de acciones, bloquear_tecla).
    Acciones posibles: callar, empezar, terminar, abortar, confirmar, cancelar, cerrar,
    y las de los atajos (atajo_titulo, atajo_consola, atajo_configuracion,
    atajo_recomendaciones, atajo_cerrar), según el diccionario 'atajos'.
    """

    def __init__(self, vk_tecla=VK_TECLAS["control_derecho"], doble_ms=450):
        self.vk = vk_tecla
        self.doble_ms = doble_ms
        self.esperando_confirmacion = False
        self.atajos = {}  # código de tecla -> acción (lo arma atajos.mapa)
        self._abajo = False
        self._t_abajo = 0
        self._otra = False
        self._ultimo_toque = None
        self._escuchando = False
        self._shift = set()
        self._bloqueadas = set()
        self._dictando = None  # tecla del atajo de dictar mientras se dicta (0.2.6)
        self.hay_lector = False  # 0.2.8: con lector, los atajos de ATAJOS_SIN_LECTOR no se toman

    def evento(self, vk, abajo, t):
        if vk in VK_SHIFTS:
            if abajo:
                self._shift.add(vk)
                if self._abajo:
                    self._otra = True
            else:
                self._shift.discard(vk)
            return [], False

        if vk == self.vk:
            return self._evento_tecla(abajo, t), False

        # Dictado (0.2.6): al soltar la tecla del atajo, termina; Escape lo cancela.
        if self._dictando is not None:
            if not abajo and vk == self._dictando:
                self._dictando = None
                self._bloqueadas.discard(vk)
                return ["dictar_terminar"], True
            if abajo and vk == self._dictando:
                return [], True  # repetición automática
            if abajo and vk == VK_ESCAPE:
                self._dictando = None
                self._bloqueadas.add(vk)
                return ["dictar_cancelar"], True

        # Cualquier otra tecla.
        if not abajo:
            if vk in self._bloqueadas:
                self._bloqueadas.discard(vk)
                return [], True
            return [], False
        if vk in self._bloqueadas:  # repetición automática de una tecla ya bloqueada
            return [], True
        self._ultimo_toque = None
        if not self._abajo:
            return [], False
        self._otra = True
        acciones = []
        if vk == VK_Q and self._shift:
            acciones.append("cerrar")
        elif self._escuchando:
            self._escuchando = False
            return ["abortar"], False
        elif vk == VK_RETURN and self.esperando_confirmacion:
            acciones.append("confirmar")
        elif vk == VK_ESCAPE and self.esperando_confirmacion:
            acciones.append("cancelar")
        elif vk in self.atajos and self._shift and self.atajos[vk] in ATAJOS_CON_SHIFT:
            acciones.append(self.atajos[vk] + "_anterior")
        elif (vk in self.atajos and not self._shift
              and not (self.hay_lector and self.atajos[vk] in ATAJOS_SIN_LECTOR)):
            acciones.append(self.atajos[vk])
            if self.atajos[vk] == "atajo_dictar":
                acciones = ["dictar_empezar"]
                self._dictando = vk
        if acciones:
            self._bloqueadas.add(vk)
            return acciones, True
        return [], False

    def _evento_tecla(self, abajo, t):
        if abajo:
            if self._abajo:  # repetición automática mientras se mantiene
                return []
            self._abajo = True
            self._otra = False
            self._t_abajo = t
            if self._ultimo_toque is not None and 0 <= t - self._ultimo_toque <= self.doble_ms:
                self._ultimo_toque = None
                self._escuchando = True
                return ["empezar"]
            return []
        if not self._abajo:
            return []
        self._abajo = False
        if self._dictando is not None:  # soltó la tecla del asistente antes que la barra
            self._bloqueadas.add(self._dictando)  # que la barra no llegue sola al programa
            self._dictando = None
            return ["dictar_terminar"]
        if self._escuchando:
            self._escuchando = False
            return ["terminar"]
        if not self._otra and 0 <= t - self._t_abajo <= MAX_TOQUE_MS:
            self._ultimo_toque = t
            return ["callar"]
        self._ultimo_toque = None
        return []


class GanchoTeclado(threading.Thread):
    """Escucha el teclado de todo Windows en un hilo propio."""

    def __init__(self, detector, al_accion):
        super().__init__(daemon=True, name="teclado")
        self.detector = detector
        self.al_accion = al_accion
        self._id_hilo = None
        self._listo = threading.Event()
        self.error = None

    def run(self):
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        LRESULT = ctypes.c_ssize_t
        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_size_t)]

        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
        user32.SetWindowsHookExW.restype = ctypes.c_void_p
        user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.CallNextHookEx.restype = LRESULT
        user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE

        WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
        WM_TIMER = 0x113
        LLKHF_INJECTED = 0x10

        def procesar(codigo, wparam, lparam):
            if codigo == 0 and wparam in (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP):
                k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if not k.flags & LLKHF_INJECTED:  # ignora las teclas que envía el propio asistente
                    try:
                        acciones, bloquear = self.detector.evento(
                            k.vkCode, wparam in (WM_KEYDOWN, WM_SYSKEYDOWN), k.time)
                        if acciones and any(a.startswith("atajo_") for a in acciones):
                            foco.permitir_primer_plano()  # 0.2.9: la ventana podrá ir al frente
                        for a in acciones:
                            self.al_accion(a)
                        if bloquear:
                            return 1
                    except Exception:
                        log.exception("Error en el gancho de teclado")
            return user32.CallNextHookEx(None, codigo, wparam, lparam)

        self._procesar = HOOKPROC(procesar)  # guardar referencia: si se pierde, Windows se cae
        self._id_hilo = kernel32.GetCurrentThreadId()
        gancho = user32.SetWindowsHookExW(13, self._procesar, kernel32.GetModuleHandleW(None), 0)
        if not gancho:
            self.error = ctypes.get_last_error()
            log.error("No se pudo instalar el gancho de teclado: %s", self.error)
            self._listo.set()
            return
        self._listo.set()
        self.reinstalado = 0
        user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
        user32.SetTimer(None, 0, REINSTALAR_GANCHO_MS, None)
        mensaje = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) > 0:
            if mensaje.message == WM_TIMER:
                # El nuevo se pone antes de sacar el viejo: no queda ningún momento
                # sin gancho, y como no se leen mensajes entre medio, ninguna tecla
                # pasa dos veces.
                nuevo = user32.SetWindowsHookExW(13, self._procesar, kernel32.GetModuleHandleW(None), 0)
                if nuevo:
                    user32.UnhookWindowsHookEx(gancho)
                    gancho = nuevo
                    self.reinstalado += 1
        user32.UnhookWindowsHookEx(gancho)

    def iniciar(self):
        if sys.platform != "win32":
            log.warning("El teclado global solo funciona en Windows en esta versión")
            return False
        self.start()
        self._listo.wait(5)
        return self.error is None

    def detener(self):
        if self._id_hilo:
            ctypes.windll.user32.PostThreadMessageW(self._id_hilo, 0x0012, 0, 0)  # WM_QUIT


def crear_gancho(detector, al_accion):
    """El gancho de teclado que corresponde al sistema: Windows o X11 (Linux)."""
    if sys.platform == "win32":
        return GanchoTeclado(detector, al_accion)
    from .teclado_linux import GanchoX11

    return GanchoX11(detector, al_accion)
