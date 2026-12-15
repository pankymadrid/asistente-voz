# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Teclado en Linux (X11), igual que en Windows: el mismo Detector y los mismos atajos.

Dos partes, como hace xcape:
- Escuchar: la extensión RECORD de X11 entrega todas las teclas del escritorio
  (también las de xdotool) sin ser administrador ni estar en el grupo "input"
  (que daría acceso a todos los teclados y ratones del equipo).
- Bloquear: RECORD solo mira. Para que Control derecho + F11 (y los demás atajos)
  no lleguen también al programa del frente, mientras Control derecho está
  apretado Kuruf toma esas teclas con XGrabKey; al soltarlo, las devuelve. Así
  Control izquierdo + F11, Alt + F4, Shift + Alt + F1, Control + Alt + T, la
  tecla Windows de xcape y las teclas de Orca siguen funcionando como siempre.

0.2.11: arreglo del error de 0.2.10. Se usaba XK.keysym_to_string, que en
python-xlib devuelve el carácter de la tecla ("a", "\\r") y no su nombre: para
Control derecho devolvía None, así que Kuruf nunca la veía. Ahora se traduce el
número de la tecla (keysym) con una tabla propia.

Funciona en sesiones X11 (MATE, Cinnamon, XFCE); no en Wayland.
"""

import itertools
import logging
import queue
import threading

log = logging.getLogger(__name__)

# Nombre de la tecla en X11 -> código de tecla de Windows (el que usa el Detector).
TECLAS_X11 = {
    "Control_R": 0xA3, "Control_L": 0xA2,
    "Return": 0x0D, "KP_Enter": 0x0D, "Escape": 0x1B,
    "q": 0x51, "Q": 0x51,
    "Shift_L": 0xA0, "Shift_R": 0xA1,
    # Teclas de los atajos (versión 0.2.3 y siguientes).
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
    "Insert": 0x2D, "KP_Insert": 0x2D, "Caps_Lock": 0x14, "Home": 0x24, "End": 0x23,
    "BackSpace": 0x08, "Pause": 0x13, "space": 0x20,
    "Down": 0x28, "Up": 0x26,  # 0.2.11: flechas (atajo de sugerencias en la consola)
    **{c: ord(c.upper()) for c in "abcdefghijklmnoprstuvwxyz"},
    **{c: ord(c) for c in "ABCDEFGHIJKLMNOPRSTUVWXYZ"},
}
OTRA_TECLA = 0x1000  # cualquier otra tecla: código propio, que el Detector trata como "otra"

# Nombre de la tecla -> número (keysym) en X11. Son fijos (X11/keysymdef.h).
KEYSYMS = {
    "Control_R": 0xFFE4, "Control_L": 0xFFE3, "Shift_L": 0xFFE1, "Shift_R": 0xFFE2,
    "Return": 0xFF0D, "KP_Enter": 0xFF8D, "Escape": 0xFF1B,
    **{f"F{n}": 0xFFBD + n for n in range(1, 13)},
    "Insert": 0xFF63, "KP_Insert": 0xFF9E, "Caps_Lock": 0xFFE5, "Home": 0xFF50, "End": 0xFF57,
    "BackSpace": 0xFF08, "Pause": 0xFF13, "space": 0x20, "Down": 0xFF54, "Up": 0xFF52,
    **{c: ord(c) for c in "abcdefghijklmnopqrstuvwxyz"},
    **{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
}
NOMBRE_DE_KEYSYM = {v: k for k, v in KEYSYMS.items()}
# Código de Windows -> keysyms de X11 que lo producen (para tomar la tecla con XGrabKey).
KEYSYMS_DE_VK = {}
for _nombre, _vk in TECLAS_X11.items():
    _ks = KEYSYMS.get(_nombre)
    if _ks is not None and _ks not in KEYSYMS_DE_VK.setdefault(_vk, []):
        KEYSYMS_DE_VK[_vk].append(_ks)

# Máscaras de modificadores de X11 (X.h).
SHIFT_MASK, LOCK_MASK, CONTROL_MASK, MOD2_MASK = 1, 2, 4, 16
VK_RETURN, VK_ESCAPE, VK_Q = 0x0D, 0x1B, 0x51

# Teclas apretadas ahora (códigos de Windows), para consola.tecla_asistente_apretada().
_apretadas = set()


def traducir(nombre_x11, keycode):
    """Nombre de X11 ('Control_R') -> código de Windows; otra tecla -> OTRA_TECLA + keycode."""
    return TECLAS_X11.get(nombre_x11, OTRA_TECLA + keycode)


def traducir_keysym(keysym, keycode):
    """0.2.11: número de la tecla en X11 (keysym) -> código de Windows."""
    return traducir(NOMBRE_DE_KEYSYM.get(keysym, ""), keycode)


def apretada(vk):
    """True si la tecla (código de Windows) está apretada ahora, según RECORD."""
    return vk in _apretadas


def mascaras(con_shift=True):
    """Las combinaciones de modificadores que hay que tomar con XGrabKey: Control siempre,
    y con o sin Shift, Bloq Mayús activado y Bloq Num activado (X las distingue)."""
    extras = [SHIFT_MASK, LOCK_MASK, MOD2_MASK] if con_shift else [LOCK_MASK, MOD2_MASK]
    resultado = []
    for n in range(len(extras) + 1):
        for combo in itertools.combinations(extras, n):
            resultado.append(CONTROL_MASK | sum(combo))
    return sorted(set(resultado))


def teclas_a_tomar(detector):
    """Códigos de Windows de las teclas que se toman mientras está apretada la tecla del
    asistente: las de los atajos, Q (Shift + Q cierra), y Enter y Escape solo si Kuruf
    está preguntando algo (igual que en Windows)."""
    vks = set(detector.atajos)
    vks.add(VK_Q)
    if detector.esperando_confirmacion:
        vks.update((VK_RETURN, VK_ESCAPE))
    return sorted(vks)


class GanchoX11(threading.Thread):
    def __init__(self, detector, al_accion):
        super().__init__(daemon=True, name="teclado-x11")
        self.detector = detector
        self.al_accion = al_accion
        self.error = None
        self._listo = threading.Event()
        self._local = None
        self._contexto = None
        self._ordenes = queue.Queue()
        self._agarre = None
        self._tomando = False

    # ------------------------------------------------------------ escuchar (RECORD)

    def run(self):
        try:
            from Xlib import X, display
            from Xlib.ext import record
            from Xlib.protocol import rq
        except ImportError as e:
            self.error = f"Falta python3-xlib: {e}"
            log.error("No se pudo preparar el teclado de X11: %s", self.error)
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
        threading.Thread(target=self._bucle_agarre, daemon=True, name="teclado-x11-agarre").start()

        def recibir(respuesta):
            if respuesta.category != record.FromServer or respuesta.client_swapped:
                return
            if not respuesta.data or respuesta.data[0] < 2:
                return
            datos = respuesta.data
            while len(datos):
                evento, datos = rq.EventField(None).parse_binary_value(datos, grabador.display, None, None)
                if evento.type not in (X.KeyPress, X.KeyRelease):
                    continue
                keysym = self._local.keycode_to_keysym(evento.detail, 0)
                self.procesar(traducir_keysym(keysym, evento.detail), evento.type == X.KeyPress,
                              evento.time)

        log.info("Teclado de X11 listo (RECORD para escuchar, XGrabKey para los atajos)")
        self._listo.set()
        grabador.record_enable_context(self._contexto, recibir)  # se queda aquí hasta detener()
        grabador.record_free_context(self._contexto)

    def procesar(self, vk, abajo, tiempo):
        """Una tecla de RECORD: al Detector, y toma o suelta las teclas de los atajos."""
        if abajo:
            _apretadas.add(vk)
        else:
            _apretadas.discard(vk)
        try:
            if vk == self.detector.vk:
                if abajo and not self._tomando:
                    self._tomando = True
                    self._ordenes.put(("tomar", teclas_a_tomar(self.detector)))
                elif not abajo and self._tomando:
                    self._tomando = False
                    self._ordenes.put(("soltar", None))
            acciones, _ = self.detector.evento(vk, abajo, tiempo)
            for a in acciones:
                self.al_accion(a)
        except Exception:
            log.exception("Error en el teclado de X11")

    # ------------------------------------------------------------ bloquear (XGrabKey)

    def _bucle_agarre(self):
        """Hilo con su propia conexión a X: toma y suelta las teclas, y descarta lo que llega."""
        try:
            from Xlib import X, display, error
            self._agarre = d = display.Display()
            raiz = d.screen().root
        except Exception:
            log.exception("No se pudo preparar el bloqueo de los atajos; los atajos igual funcionan")
            return
        tomadas = []
        while True:
            try:
                orden, dato = self._ordenes.get(timeout=0.05)
            except queue.Empty:
                orden = None
            try:
                if orden == "tomar":
                    tomadas = self._tomar(d, raiz, dato, X, error)
                elif orden == "soltar":
                    for keycode, mascara in tomadas:
                        raiz.ungrab_key(keycode, mascara)
                    d.sync()
                    tomadas = []
                elif orden == "fin":
                    return
                while d.pending_events():
                    d.next_event()  # las teclas tomadas llegan aquí y no van al programa
            except Exception:
                log.exception("Error al tomar o soltar las teclas de los atajos")

    def _tomar(self, d, raiz, vks, X, error):
        tomadas, fallaron, vistos = [], [], set()
        for vk in vks:
            for keysym in KEYSYMS_DE_VK.get(vk, []):
                keycode = d.keysym_to_keycode(keysym)
                if not keycode or keycode in vistos:
                    continue
                vistos.add(keycode)
                for mascara in mascaras():
                    atrapar = error.CatchError(error.BadAccess)
                    raiz.grab_key(keycode, mascara, False, X.GrabModeAsync, X.GrabModeAsync,
                                  onerror=atrapar)
                    d.sync()
                    if atrapar.get_error():
                        fallaron.append(f"{vk:#x}")
                    else:
                        tomadas.append((keycode, mascara))
        if fallaron:
            log.warning("Otro programa ya usa estas combinaciones con Control: %s",
                        ", ".join(sorted(set(fallaron))))
        return tomadas

    # ------------------------------------------------------------ iniciar y detener

    def iniciar(self):
        self.start()
        self._listo.wait(5)
        return self.error is None

    def detener(self):
        self._ordenes.put(("soltar", None))
        self._ordenes.put(("fin", None))
        if self._local is not None and self._contexto is not None:
            try:
                self._local.record_disable_context(self._contexto)
                self._local.flush()
            except Exception:
                log.exception("Error al detener el teclado de X11")
