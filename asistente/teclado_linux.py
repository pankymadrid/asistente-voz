# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Tecla para hablar en Linux, con el método de X11 (extensión RECORD).

Sin probar todavía: se preparó en Windows. Funciona en sesiones X11, como
Cinnamon y XFCE; no en Wayland.

Por qué X11 y no el grupo "input": la extensión RECORD de X11 deja ver las
teclas de todo el escritorio sin agregar al usuario a ningún grupo especial
(el grupo "input" daría acceso a todos los teclados y ratones del equipo).
Limitación: con RECORD el asistente ve las teclas pero no puede bloquearlas,
así que Enter y Escape llegan también al programa que está adelante cuando
se confirma con Control derecho + Enter.

Reutiliza el mismo Detector que Windows: aquí solo se traducen las teclas de
X11 a los códigos de Windows que entiende el Detector.
"""

import logging
import threading

log = logging.getLogger(__name__)

# Nombre de la tecla en X11 -> código de tecla de Windows (el que usa el Detector).
TECLAS_X11 = {
    "Control_R": 0xA3, "Control_L": 0xA2,
    "Return": 0x0D, "KP_Enter": 0x0D, "Escape": 0x1B,
    "q": 0x51, "Q": 0x51,
    "Shift_L": 0xA0, "Shift_R": 0xA1,
    # Teclas de los atajos (versión 0.2.3).
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
    "Insert": 0x2D, "KP_Insert": 0x2D, "Caps_Lock": 0x14, "Home": 0x24, "End": 0x23,
    "BackSpace": 0x08, "Pause": 0x13, "space": 0x20,
    **{c: ord(c.upper()) for c in "abcdefghijklmnoprstuvwxyz"},
    **{c: ord(c) for c in "ABCDEFGHIJKLMNOPRSTUVWXYZ"},
}
OTRA_TECLA = 0x1000  # cualquier otra tecla: código propio, que el Detector trata como "otra"


def traducir(nombre_x11, keycode):
    return TECLAS_X11.get(nombre_x11, OTRA_TECLA + keycode)


class GanchoX11(threading.Thread):
    def __init__(self, detector, al_accion):
        super().__init__(daemon=True, name="teclado-x11")
        self.detector = detector
        self.al_accion = al_accion
        self.error = None
        self._listo = threading.Event()
        self._local = None
        self._contexto = None

    def run(self):
        try:
            from Xlib import XK, X, display
            from Xlib.ext import record
            from Xlib.protocol import rq
        except ImportError as e:
            self.error = f"Falta python3-xlib: {e}"
            self._listo.set()
            return
        try:
            self._local = display.Display()
            grabador = display.Display()
            if not grabador.has_extension("RECORD"):
                raise RuntimeError("El servidor X no tiene la extensión RECORD (¿sesión Wayland?)")
            self._contexto = grabador.record_create_context(0, [record.AllClients], [{
                "core_requests": (0, 0), "core_replies": (0, 0),
                "ext_requests": (0, 0, 0, 0), "ext_replies": (0, 0, 0, 0),
                "delivered_events": (0, 0), "device_events": (X.KeyPress, X.KeyRelease),
                "errors": (0, 0), "client_started": False, "client_died": False}])
        except Exception as e:
            log.exception("No se pudo preparar el teclado de X11")
            self.error = str(e)
            self._listo.set()
            return

        def recibir(respuesta):
            if respuesta.category != record.FromServer or respuesta.client_swapped:
                return
            datos = respuesta.data
            while len(datos):
                evento, datos = rq.EventField(None).parse_binary_value(datos, grabador.display, None, None)
                if evento.type not in (X.KeyPress, X.KeyRelease):
                    continue
                keysym = self._local.keycode_to_keysym(evento.detail, 0)
                vk = traducir(XK.keysym_to_string(keysym) or "", evento.detail)
                try:
                    acciones, _ = self.detector.evento(vk, evento.type == X.KeyPress, evento.time)
                    for a in acciones:
                        self.al_accion(a)
                except Exception:
                    log.exception("Error en el teclado de X11")

        self._listo.set()
        grabador.record_enable_context(self._contexto, recibir)  # se queda aquí hasta detener()
        grabador.record_free_context(self._contexto)

    def iniciar(self):
        self.start()
        self._listo.wait(5)
        return self.error is None

    def detener(self):
        if self._local is not None and self._contexto is not None:
            try:
                self._local.record_disable_context(self._contexto)
                self._local.flush()
            except Exception:
                log.exception("Error al detener el teclado de X11")
