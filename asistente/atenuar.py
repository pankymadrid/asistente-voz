# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.10: bajar el volumen de los demás programas mientras Kuruf escucha.

Al apretar la tecla para hablar, al dictar y al probar un micrófono, los
programas que están sonando (música, videos, navegador) bajan al porcentaje
elegido de su volumen (20 % por defecto). Apenas se suelta la tecla o termina
la prueba, cada uno vuelve a su nivel anterior.

- No se baja la voz de NVDA ni la de Kuruf (ni la de Orca o speech-dispatcher
  en Linux), ni los sonidos del sistema.
- Windows: control de volumen por programa (sesiones de audio de Core Audio:
  IAudioSessionManager2 e ISimpleAudioVolume), con ctypes, sin librerías extra.
- Linux: pactl (sirve con PulseAudio y con PipeWire, que trae pipewire-pulse).
- Protección: mientras los volúmenes están bajados se anotan en
  volumenes_bajados.json (carpeta de datos). Si Kuruf se cierra, falla o se
  apaga el equipo mientras escucha, se devuelven al cerrar (atexit) o, si eso
  no alcanzó a pasar, al volver a abrir Kuruf. Además, si por algún motivo
  nunca llega la orden de subir, se suben solos a los SEGURO_SEGUNDOS.
- Si el volumen de un programa se cambió a mano mientras estaba bajado, no se
  toca: se respeta el cambio.

Todo corre en un hilo propio, en orden, para no demorar la escucha.
"""

import atexit
import ctypes
import json
import logging
import os
import queue
import re
import shutil
import subprocess
import sys
import threading

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"
ARCHIVO = "volumenes_bajados.json"
SEGURO_SEGUNDOS = 90          # tope: la escucha dura como máximo 60 segundos
PORCENTAJES = ("10", "20", "30", "40", "50")
# Programas que nunca se bajan: lectores de pantalla y voces.
NO_BAJAR = {"nvda.exe", "nvda_slave.exe", "nvda_eoaproxy.exe", "narrator.exe", "jfw.exe",
            "kuruf.exe", "orca", "speech-dispatcher", "sd_espeak-ng", "sd_espeak", "sd_dummy",
            "sd_generic", "espeak", "espeak-ng", "spd-say"}

# Core Audio (audiopolicy.h).
IID_SESSION_MANAGER2 = "{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}"
IID_SESSION_CONTROL2 = "{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}"
IID_SIMPLE_VOLUME = "{87CE5498-68D6-44E5-9215-6DA47EF883D8}"
SESION_ACTIVA = 1  # AudioSessionStateActive: está sonando


# ================================================================ reglas (se prueban sin sonido)

def nivel_bajado(original, porcentaje):
    """Volumen (0 a 1) al que baja un programa: el porcentaje de su volumen actual."""
    return round(max(0.0, min(1.0, original * porcentaje / 100.0)), 4)


def se_puede_subir(actual, puesto, tolerancia=0.02):
    """True si el volumen sigue como lo dejó Kuruf (si la persona lo cambió, no se toca)."""
    return abs(actual - puesto) <= tolerancia


def no_bajar(nombre_programa, pid, propio=None):
    """True para los programas que nunca se bajan (voz de NVDA, de Kuruf...)."""
    propio = os.getpid() if propio is None else propio
    if pid in (0, propio):
        return True
    nombre = os.path.basename(nombre_programa or "").lower()
    # 0.2.11: en Linux, todos los módulos de voz de speech-dispatcher (sd_piper, sd_espeak-ng...)
    # y Piper, que es la voz de Orca en el equipo de Panky.
    return nombre in NO_BAJAR or nombre.startswith("sd_") or nombre.startswith("piper")


# ================================================================ Windows

def _nombre_proceso(pid):
    from ctypes import wintypes

    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        largo = wintypes.DWORD(520)
        buf = ctypes.create_unicode_buffer(520)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(largo)):
            return buf.value
        return ""
    finally:
        k32.CloseHandle(h)


def _sesiones_windows():
    """[(pid, nombre del programa, activa, ISimpleAudioVolume)] de todas las salidas activas.
    Quien llama debe soltar cada interfaz."""
    from . import com, sistema

    resultado = []
    com.inicializar()
    with sistema._enumerador() as e:
        with e.obtener(3, (ctypes.c_int, sistema.SALIDA), (ctypes.c_ulong, sistema.ACTIVO)) as coleccion:
            cuantos = ctypes.c_uint()
            coleccion.metodo(3, ctypes.POINTER(ctypes.c_uint))(ctypes.byref(cuantos))
            for i in range(cuantos.value):
                with coleccion.obtener(4, (ctypes.c_uint, i)) as dispositivo:
                    try:
                        resultado += _sesiones_de(dispositivo)
                    except OSError:
                        log.exception("No se pudieron leer los programas de una salida")
    return resultado


def _sesiones_de(dispositivo):
    from . import com

    p = ctypes.c_void_p()
    dispositivo.metodo(3, ctypes.POINTER(com.GUID), ctypes.c_ulong, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_void_p))(
        ctypes.byref(com.guid(IID_SESSION_MANAGER2)), com.CLSCTX_ALL, None, ctypes.byref(p))  # Activate
    lista = []
    with com.Interfaz(p) as gestor:
        with gestor.obtener(5) as enumerador:  # GetSessionEnumerator
            cuantas = ctypes.c_int()
            enumerador.metodo(3, ctypes.POINTER(ctypes.c_int))(ctypes.byref(cuantas))
            for i in range(cuantas.value):
                with enumerador.obtener(4, (ctypes.c_int, i)) as control:  # GetSession
                    estado = ctypes.c_int()
                    control.metodo(3, ctypes.POINTER(ctypes.c_int))(ctypes.byref(estado))  # GetState
                    with _consultar(control, IID_SESSION_CONTROL2) as control2:
                        pid = ctypes.c_ulong()
                        try:
                            control2.metodo(14, ctypes.POINTER(ctypes.c_ulong))(ctypes.byref(pid))
                        except OSError:  # sesión de varios procesos: se deja como está
                            continue
                    volumen = _consultar(control, IID_SIMPLE_VOLUME)
                    lista.append((pid.value, _nombre_proceso(pid.value) if pid.value else "",
                                  estado.value == SESION_ACTIVA, volumen))
    return lista


def _consultar(interfaz, iid):
    """QueryInterface."""
    from . import com

    p = ctypes.c_void_p()
    interfaz.metodo(0, ctypes.POINTER(com.GUID), ctypes.POINTER(ctypes.c_void_p))(
        ctypes.byref(com.guid(iid)), ctypes.byref(p))
    return com.Interfaz(p)


def _leer_volumen(volumen):
    nivel = ctypes.c_float()
    volumen.metodo(4, ctypes.POINTER(ctypes.c_float))(ctypes.byref(nivel))  # GetMasterVolume
    return nivel.value


def _poner_volumen(volumen, nivel):
    volumen.metodo(3, ctypes.c_float, ctypes.c_void_p)(nivel, None)  # SetMasterVolume


class _Windows:
    def bajar(self, porcentaje):
        """{clave: (original, puesto)} de los programas que se bajaron."""
        bajados = {}
        for pid, nombre, activa, volumen in _sesiones_windows():
            with volumen:
                if not activa or no_bajar(nombre, pid):
                    continue
                try:
                    original = _leer_volumen(volumen)
                    puesto = nivel_bajado(original, porcentaje)
                    if puesto < original:
                        _poner_volumen(volumen, puesto)
                        bajados[f"{pid}|{os.path.basename(nombre).lower()}"] = (original, puesto)
                except OSError:
                    log.exception("No se pudo bajar el volumen de %s", nombre)
        return bajados

    def subir(self, bajados):
        quedan = dict(bajados)
        for pid, nombre, _activa, volumen in _sesiones_windows():
            with volumen:
                clave = f"{pid}|{os.path.basename(nombre).lower()}"
                if clave not in bajados:
                    continue
                original, puesto = bajados[clave]
                try:
                    if se_puede_subir(_leer_volumen(volumen), puesto):
                        _poner_volumen(volumen, original)
                except OSError:
                    log.exception("No se pudo subir el volumen de %s", nombre)
                quedan.pop(clave, None)
        return quedan  # los que ya no existen (el programa se cerró)


# ================================================================ Linux (pactl)

def leer_sink_inputs(texto):
    """De 'pactl list sink-inputs': [{'id', 'volumen' (%), 'pid', 'programa', 'corriendo'}]."""
    lista, actual = [], None
    for linea in texto.splitlines():
        limpia = linea.strip()
        m = re.match(r"^(?:Sink Input|Entrada del destino|Entrada de destino) #(\d+)", limpia)
        if m:
            actual = {"id": m.group(1), "volumen": None, "pid": 0, "programa": "", "corriendo": True}
            lista.append(actual)
            continue
        if actual is None:
            continue
        if limpia.startswith(("Volume:", "Volumen:")) and actual["volumen"] is None:
            porcentajes = re.findall(r"(\d+)%", limpia)
            if porcentajes:
                actual["volumen"] = max(int(p) for p in porcentajes)
        elif limpia.startswith(("Corked:", "Taponado:")):
            actual["corriendo"] = limpia.split(":", 1)[1].strip().lower() in ("no",)
        elif limpia.startswith("application.process.id"):
            try:
                actual["pid"] = int(limpia.split("=", 1)[1].strip().strip('"'))
            except ValueError:
                pass
        elif limpia.startswith("application.process.binary"):
            actual["programa"] = limpia.split("=", 1)[1].strip().strip('"')
    return [d for d in lista if d["volumen"] is not None]


class _Linux:
    def _lista(self):
        if not shutil.which("pactl"):
            return []
        r = subprocess.run(["pactl", "list", "sink-inputs"], capture_output=True, text=True, timeout=5,
                           env={**os.environ, "LC_ALL": "C"})
        return leer_sink_inputs(r.stdout)

    def bajar(self, porcentaje):
        bajados = {}
        for d in self._lista():
            if not d["corriendo"] or no_bajar(d["programa"], d["pid"]):
                continue
            puesto = round(d["volumen"] * porcentaje / 100)
            if puesto < d["volumen"]:
                subprocess.run(["pactl", "set-sink-input-volume", d["id"], f"{puesto}%"], timeout=5)
                bajados[f"{d['id']}|{d['programa']}"] = (d["volumen"], puesto)
        return bajados

    def subir(self, bajados):
        quedan = dict(bajados)
        for d in self._lista():
            clave = f"{d['id']}|{d['programa']}"
            if clave in bajados:
                original, puesto = bajados[clave]
                if abs(d["volumen"] - puesto) <= 2:
                    subprocess.run(["pactl", "set-sink-input-volume", d["id"], f"{original}%"], timeout=5)
                quedan.pop(clave, None)
        return quedan


# ================================================================ el atenuador

class Atenuador:
    """bajar() y subir() se pueden llamar desde cualquier hilo y se pueden anidar
    (por ejemplo, escuchar mientras se prueba el micrófono): sube cuando terminan todos."""

    def __init__(self, config=None, carpeta=None, sistema=None):
        self.config = config
        self.carpeta = carpeta
        self.sistema = sistema
        self._usos = 0
        self._bajados = {}
        self._candado = threading.Lock()
        self._cola = None
        self._seguro = None

    # ------------------------------------------------------------ ajustes

    def activo(self):
        if self.config is None:
            return False
        try:
            return bool(self.config.get("sonido", "atenuar"))
        except KeyError:
            return False

    def porcentaje(self):
        try:
            return int(self.config.get("sonido", "atenuar_porcentaje"))
        except (KeyError, ValueError, TypeError, AttributeError):
            return 20

    def _sistema(self):
        if self.sistema is None:
            self.sistema = _Windows() if EN_WINDOWS else _Linux()
        return self.sistema

    def _archivo(self):
        if self.carpeta is None:
            from .configuracion import carpeta_datos

            self.carpeta = carpeta_datos()
        from pathlib import Path

        return Path(self.carpeta) / ARCHIVO

    # ------------------------------------------------------------ hilo propio

    def _enviar(self, tarea):
        with self._candado:
            if self._cola is None:
                self._cola = queue.Queue()
                threading.Thread(target=self._bucle, args=(self._cola,), daemon=True,
                                 name="atenuar").start()
            self._cola.put(tarea)

    def _bucle(self, cola):
        while True:
            tarea = cola.get()
            if tarea is None:
                return
            try:
                tarea()
            except Exception:
                log.exception("Error al cambiar el volumen de los programas")
            finally:
                cola.task_done()

    def esperar(self, segundos=5):
        """Espera a que terminen los cambios pendientes (pruebas y cierre)."""
        cola = self._cola
        if cola is None:
            return
        listo = threading.Event()
        cola.put(listo.set)
        listo.wait(segundos)

    # ------------------------------------------------------------ bajar y subir

    def bajar(self):
        if not self.activo():
            return
        with self._candado:
            self._usos += 1
            primero = self._usos == 1
        if primero:
            self._enviar(self._bajar_ahora)
            self._armar_seguro()

    def subir(self):
        with self._candado:
            if self._usos == 0:
                return
            self._usos -= 1
            ultimo = self._usos == 0
        if ultimo:
            self._desarmar_seguro()
            self._enviar(self._subir_ahora)

    def subir_todo(self):
        """Sube todo ya, sin importar cuántos usos quedaban (al cerrar Kuruf o por el seguro)."""
        with self._candado:
            self._usos = 0
        self._desarmar_seguro()
        self._enviar(self._subir_ahora)

    def _bajar_ahora(self):
        # Si la tecla se suelta mientras se bajaba, la tarea de subir ya está en la cola,
        # detrás de esta: los volúmenes vuelven igual.
        bajados = self._sistema().bajar(self.porcentaje())
        with self._candado:
            self._bajados.update(bajados)
        if bajados:
            log.info("Volumen bajado al %s %% mientras escucho: %s", self.porcentaje(),
                     ", ".join(sorted(k.split("|", 1)[1] for k in bajados)))
            self._anotar()

    def _subir_ahora(self):
        with self._candado:
            bajados, self._bajados = self._bajados, {}
        if not bajados:
            self._borrar_anotacion()
            return
        self._sistema().subir(bajados)
        log.info("Volumen devuelto a %d programa(s)", len(bajados))
        self._borrar_anotacion()

    # ------------------------------------------------------------ protección

    def _armar_seguro(self):
        self._desarmar_seguro()
        self._seguro = threading.Timer(SEGURO_SEGUNDOS, self._por_seguro)
        self._seguro.daemon = True
        self._seguro.start()

    def _desarmar_seguro(self):
        seguro, self._seguro = self._seguro, None
        if seguro is not None:
            seguro.cancel()

    def _por_seguro(self):
        log.warning("Pasaron %s segundos con el volumen bajado: lo devuelvo", SEGURO_SEGUNDOS)
        self.subir_todo()

    def _anotar(self):
        try:
            with self._candado:
                datos = {"sistema": "windows" if EN_WINDOWS else "linux", "bajados": self._bajados}
            archivo = self._archivo()
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_text(json.dumps(datos), encoding="utf-8")
        except OSError:
            log.exception("No se pudo anotar los volúmenes bajados")

    def _borrar_anotacion(self):
        try:
            self._archivo().unlink()
        except FileNotFoundError:
            pass
        except OSError:
            log.exception("No se pudo borrar %s", ARCHIVO)

    def recuperar(self):
        """Al iniciar Kuruf: si quedaron volúmenes bajados (Kuruf se cerró mientras escuchaba),
        los devuelve. Devuelve cuántos había anotados."""
        try:
            datos = json.loads(self._archivo().read_text(encoding="utf-8"))
            bajados = {k: tuple(v) for k, v in datos.get("bajados", {}).items()}
        except FileNotFoundError:
            return 0
        except (OSError, ValueError, AttributeError, TypeError):
            log.exception("%s dañado", ARCHIVO)
            self._borrar_anotacion()
            return 0
        if bajados:
            log.warning("Kuruf se cerró con %d volumen(es) bajado(s): los devuelvo", len(bajados))
            try:
                self._sistema().subir(bajados)
            except Exception:
                log.exception("No se pudieron devolver los volúmenes")
        self._borrar_anotacion()
        return len(bajados)

    def al_cerrar(self):
        """atexit: si Kuruf se cierra mientras escucha, devuelve los volúmenes."""
        with self._candado:
            bajados, self._bajados = self._bajados, {}
            self._usos = 0
        self._desarmar_seguro()
        if bajados:
            try:
                self._sistema().subir(bajados)
                self._borrar_anotacion()
            except Exception:
                log.exception("No se pudieron devolver los volúmenes al cerrar")


_global = None


def global_(config=None):
    """El atenuador de Kuruf (uno solo para todo el programa)."""
    global _global
    if _global is None:
        _global = Atenuador(config)
        atexit.register(_global.al_cerrar)
    elif config is not None:
        _global.config = config
    return _global
