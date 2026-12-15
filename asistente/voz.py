# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Hablar.

Por defecto habla por el lector de pantalla: NVDA en Windows, Orca en Linux.
Si no está, usa la voz del sistema: en Windows, la voz predeterminada
(SAPI 5 u OneCore); en Linux, speech-dispatcher (la misma que usa Orca).

Se puede elegir cualquier voz instalada en el sistema, gratuita o comprada.
El proyecto no incluye ni vende voces de propietario: solo usa las que la
persona ya tiene instaladas con su propia licencia.

Cada forma de hablar es un "motor", como los controladores de sintetizador de NVDA.
"""

import ctypes
import logging
import queue
import shutil
import subprocess
import sys
import threading
import time

from .configuracion import DLL_NVDA

log = logging.getLogger(__name__)

SVSF_ASINCRONO = 1
SVSF_PURGAR = 2
PREFIJO_ONECORE = "onecore:"
CATEGORIA_ONECORE = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices"


# ------------------------------------------------------------------ Windows

class MotorNVDA:
    """Habla por NVDA usando su cliente oficial (nvdaControllerClient.dll)."""

    nombre = "NVDA"

    def __init__(self):
        self.dll = None
        if sys.platform != "win32":
            return
        try:
            dll = ctypes.windll.LoadLibrary(str(DLL_NVDA))
            dll.nvdaController_speakText.argtypes = [ctypes.c_wchar_p]
            dll.nvdaController_speakText.restype = ctypes.c_ulong
            dll.nvdaController_cancelSpeech.restype = ctypes.c_ulong
            dll.nvdaController_testIfRunning.restype = ctypes.c_ulong
            self.dll = dll
        except OSError:
            log.warning("No se pudo cargar %s", DLL_NVDA)

    def disponible(self):
        return self.dll is not None and self.dll.nvdaController_testIfRunning() == 0

    def decir(self, texto):
        self.dll.nvdaController_cancelSpeech()
        self.dll.nvdaController_speakText(texto)

    def callar(self):
        if self.dll is not None:
            self.dll.nvdaController_cancelSpeech()

    def esperar(self, maximo=3.0):
        pass  # NVDA sigue hablando aunque el asistente se cierre


# Idioma del asistente -> (final del código de idioma de Windows, palabras en la descripción).
# Los códigos de Windows para español terminan en "0a" (80a, c0a) y para inglés en "09" (409, 809).
CODIGOS_IDIOMA = {"es": ("0a", ("spanish", "español")), "en": ("09", ("english", "inglés"))}


def _es_del_idioma(token, idioma="es"):
    final, palabras = CODIGOS_IDIOMA.get(idioma, CODIGOS_IDIOMA["es"])
    try:
        idiomas = token.GetAttribute("Language").lower().split(";")
        if any(i.strip().endswith(final) for i in idiomas):
            return True
    except Exception:
        pass
    d = token.GetDescription().lower()
    return any(p in d for p in palabras)


def _es_espanol(token):
    return _es_del_idioma(token, "es")


def _tokens_onecore():
    import win32com.client

    try:
        categoria = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
        categoria.SetId(CATEGORIA_ONECORE, False)
        return list(categoria.EnumerateTokens())
    except Exception:
        return []


def listar_voces_sapi():
    """Voces instaladas en Windows: [(clave, texto para mostrar)].

    Incluye las voces SAPI 5 (las de Windows y las compradas aparte) y las OneCore.
    """
    if sys.platform != "win32":
        return []
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    sp = win32com.client.Dispatch("SAPI.SpVoice")
    voces = [(v.GetDescription(), f"{v.GetDescription()} (SAPI 5)") for v in sp.GetVoices()]
    voces += [(PREFIJO_ONECORE + t.GetDescription(), f"{t.GetDescription()} (Windows OneCore)")
              for t in _tokens_onecore()]
    return voces


def elegir_voz(sp, clave):
    """Pone la voz pedida. Sin clave: la voz predeterminada de Windows si es en
    español; si no, la primera voz en español que encuentre."""
    if clave:
        if clave.startswith(PREFIJO_ONECORE):
            tokens = _tokens_onecore()
            clave = clave[len(PREFIJO_ONECORE):]
        else:
            tokens = list(sp.GetVoices())
        for t in tokens:
            if t.GetDescription() == clave:
                sp.Voice = t
                return
        log.warning("No encontré la voz %r; uso la predeterminada", clave)
    from . import textos

    idioma = textos.actual()
    if _es_del_idioma(sp.Voice, idioma):
        return
    for t in list(sp.GetVoices()) + _tokens_onecore():
        if _es_del_idioma(t, idioma):
            sp.Voice = t
            return


class MotorSAPI:
    """Voz del sistema en Windows (SAPI 5 y OneCore), en su propio hilo (COM)."""

    nombre = "voz de Windows"

    def __init__(self, voz="", velocidad=0):
        self._voz = voz
        self._velocidad = velocidad
        self._cola = queue.Queue()
        self._hilo = threading.Thread(target=self._bucle, daemon=True, name="voz-sapi")
        self._hilo.start()

    def _bucle(self):
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        sp = win32com.client.Dispatch("SAPI.SpVoice")
        self._aplicar(sp)
        while True:
            operacion, dato = self._cola.get()
            try:
                if operacion == "decir":
                    sp.Speak(dato, SVSF_ASINCRONO | SVSF_PURGAR)
                elif operacion == "callar":
                    sp.Speak("", SVSF_ASINCRONO | SVSF_PURGAR)
                elif operacion == "ajustar":
                    self._voz, self._velocidad = dato
                    self._aplicar(sp)
                elif operacion == "esperar":
                    sp.WaitUntilDone(int(dato[0] * 1000))
                    dato[1].set()
                elif operacion == "nombre":
                    dato[0].append(sp.Voice.GetDescription())
                    dato[1].set()
            except Exception:
                log.exception("Error de la voz de Windows")
                if operacion in ("esperar", "nombre"):
                    dato[1].set()

    def _aplicar(self, sp):
        elegir_voz(sp, self._voz)
        sp.Rate = self._velocidad

    def disponible(self):
        return True

    def decir(self, texto):
        self._cola.put(("decir", texto))

    def callar(self):
        self._cola.put(("callar", None))

    def ajustar(self, voz, velocidad):
        self._cola.put(("ajustar", (voz, velocidad)))

    def esperar(self, maximo=3.0):
        listo = threading.Event()
        self._cola.put(("esperar", (maximo, listo)))
        listo.wait(maximo + 1)

    def voz_actual(self):
        """Nombre de la voz que está usando (para pruebas y diagnóstico)."""
        respuesta, listo = [], threading.Event()
        self._cola.put(("nombre", (respuesta, listo)))
        listo.wait(5)
        return respuesta[0] if respuesta else ""


# -------------------------------------------------------------------- Linux
# Sin probar todavía: este equipo es Windows. Quedan listos para la distribución Linux.

class MotorOrca:
    """Habla por Orca con su control remoto por D-Bus (PresentMessage: voz y braille)."""

    nombre = "Orca"
    DESTINO = ["--dest", "org.gnome.Orca1.Service", "--object-path", "/org/gnome/Orca1/Service"]

    def __init__(self):
        self._gdbus = shutil.which("gdbus")
        self._revisado = (0.0, False)

    def disponible(self):
        if not self._gdbus:
            return False
        hora, valor = self._revisado
        if time.time() - hora < 10:
            return valor
        try:
            r = subprocess.run([self._gdbus, "call", "--session", *self.DESTINO, "--method",
                                "org.gnome.Orca1.Service.GetVersion"],
                               capture_output=True, timeout=2)
            valor = r.returncode == 0
        except (OSError, subprocess.SubprocessError):
            valor = False
        self._revisado = (time.time(), valor)
        return valor

    def decir(self, texto):
        subprocess.Popen([self._gdbus, "call", "--session", *self.DESTINO, "--method",
                          "org.gnome.Orca1.Service.PresentMessage", texto],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def callar(self):
        # Orca habla por speech-dispatcher: cancelar ahí también calla a Orca.
        if shutil.which("spd-say"):
            subprocess.Popen(["spd-say", "-C"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def esperar(self, maximo=3.0):
        pass


def _leer_voz_conf(archivo=None):
    """~/.config/poto/voz.conf (lo escriben Poto 6 y Poto 7): la velocidad y el tono que usa
    la voz de la terminal, iguales a los de Orca. {clave: valor}."""
    from pathlib import Path

    archivo = Path(archivo) if archivo else Path.home() / ".config" / "poto" / "voz.conf"
    datos = {}
    try:
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.lstrip().startswith("#"):
                clave, valor = linea.split("=", 1)
                datos[clave.strip()] = valor.strip()
    except OSError:
        pass
    return datos


def _leer_orca(archivo=None):
    """(velocidad, tono) de la voz de Orca (0 a 100 y 0 a 10), o (None, None)."""
    import json
    from pathlib import Path

    archivo = Path(archivo) if archivo else Path.home() / ".local" / "share" / "orca" / "user-settings.conf"
    try:
        voz = json.loads(archivo.read_text(encoding="utf-8"))["general"]["voices"]["default"]
        return voz.get("rate"), voz.get("average-pitch")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None, None


def velocidad_como_orca(voz_conf=None, orca=None):
    """0.2.11: (velocidad, tono, módulo, voz) para spd-say, iguales a los de Orca.
    Primero lo que dejó Poto en voz.conf; si no está, se calcula de los ajustes de Orca
    con la misma fórmula que usa Orca para speech-dispatcher."""
    datos = _leer_voz_conf(voz_conf)
    try:
        if "SPD_RATE" in datos:
            return (int(datos["SPD_RATE"]), int(datos.get("SPD_PITCH", 0) or 0),
                    datos.get("SPD_MODULO", "piper") or "piper", datos.get("SPD_VOZ", ""))
    except ValueError:
        pass
    rate, tono = _leer_orca(orca)
    r = int(2 * max(0, min(99, float(rate))) - 98) if rate is not None else 0
    p = int(20 * max(0, min(9.9, float(tono))) - 90) if tono is not None else 0
    return max(-100, min(100, r)), max(-100, min(100, p)), "piper", ""


class MotorSpeechd:
    """Voz del sistema en Linux: speech-dispatcher.

    0.2.11: igual que la voz de Orca (módulo piper, voz es_ES MALE1 en el equipo de Panky)
    y a la misma velocidad. Habla con la prioridad "important" de speech-dispatcher: Orca
    no la interrumpe ni habla encima; un toque de Control derecho la calla (spd-say -C)."""

    nombre = "speech-dispatcher"

    def __init__(self, voz="", velocidad=0):
        self._voz = voz
        self._velocidad = velocidad
        self._proceso = None
        self._modulos = None

    def disponible(self):
        return shutil.which("spd-say") is not None

    def ajustar(self, voz, velocidad):
        self._voz, self._velocidad = voz, velocidad

    def _hay_modulo(self, modulo):
        if self._modulos is None:
            try:
                r = subprocess.run(["spd-say", "-O"], capture_output=True, text=True, timeout=5)
                self._modulos = {l.strip().lower() for l in r.stdout.splitlines()[1:] if l.strip()}
            except (OSError, subprocess.SubprocessError):
                self._modulos = set()
        return modulo.lower() in self._modulos

    def orden(self, texto):
        """La línea de spd-say para decir el texto (separada para poder probarla)."""
        from . import textos

        rate, pitch, modulo, voz = velocidad_como_orca()
        if self._velocidad:  # si la persona eligió otra velocidad en Kuruf, manda esa
            rate = max(-100, min(100, int(self._velocidad) * 10))
        orden = ["spd-say", "-w", "-l", textos.actual() or "es", "-r", str(rate), "-p", str(pitch),
                 "-P", "important"]
        if modulo and self._hay_modulo(modulo):
            orden += ["-o", modulo]
        if self._voz or voz:
            orden += ["-y", self._voz or voz]
        return orden + ["--", texto]

    def decir(self, texto):
        subprocess.run(["spd-say", "-C"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._proceso = subprocess.Popen(self.orden(texto), stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL)

    def callar(self):
        subprocess.Popen(["spd-say", "-C"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def esperar(self, maximo=3.0):
        if self._proceso is None:
            return
        try:
            self._proceso.wait(timeout=maximo)
        except subprocess.TimeoutExpired:
            pass


# ---------------------------------------------------------------- elección

class Voz:
    """Elige el motor según la configuración y recuerda lo último dicho."""

    def __init__(self, config):
        self.config = config
        self.windows = sys.platform == "win32"
        self.lector = MotorNVDA() if self.windows else MotorOrca()
        self._sistema = None
        self.ultimo = ""

    @property
    def sistema(self):
        if self._sistema is None:
            voz, velocidad = self.config.get("voz", "voz_propia"), self.config.get("voz", "velocidad")
            self._sistema = MotorSAPI(voz, velocidad) if self.windows else MotorSpeechd(voz, velocidad)
        return self._sistema

    def motor(self):
        if self.config.get("voz", "motor") == "auto" and self.lector.disponible():
            return self.lector
        return self.sistema

    def decir(self, texto, recordar=True):
        log.info("DICE: %s", texto)
        if recordar:
            self.ultimo = texto
        try:
            self.motor().decir(texto)
        except Exception:
            log.exception("No se pudo hablar")

    def callar(self):
        try:
            self.lector.callar()
            if self._sistema is not None:
                self._sistema.callar()
        except Exception:
            log.exception("No se pudo callar")

    def aplicar_config(self):
        if self._sistema is not None:
            self._sistema.ajustar(self.config.get("voz", "voz_propia"),
                                  self.config.get("voz", "velocidad"))

    def esperar(self, maximo=3.0):
        """Espera a que termine de hablar la voz del sistema (antes de cerrar)."""
        if self._sistema is not None:
            self._sistema.esperar(maximo)
