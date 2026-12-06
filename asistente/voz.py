# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Hablar: por NVDA si está abierto, o con la voz propia (SAPI de Windows).

Cada forma de hablar es un "motor", como los controladores de sintetizador
de NVDA. Más adelante se agregarán los motores de Orca y speech-dispatcher.
"""

import ctypes
import logging
import queue
import sys
import threading

from .configuracion import DLL_NVDA

log = logging.getLogger(__name__)

SVSF_ASINCRONO = 1
SVSF_PURGAR = 2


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
        # NVDA sigue hablando aunque el asistente se cierre: no hace falta esperar.
        pass


def listar_voces_sapi():
    """Nombres de las voces SAPI instaladas en Windows."""
    if sys.platform != "win32":
        return []
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    sp = win32com.client.Dispatch("SAPI.SpVoice")
    return [v.GetDescription() for v in sp.GetVoices()]


def elegir_voz(sp, descripcion):
    """Pone la voz pedida; si no hay, la primera en español."""
    voces = list(sp.GetVoices())
    for v in voces:
        if descripcion and v.GetDescription() == descripcion:
            sp.Voice = v
            return
    for v in voces:
        d = v.GetDescription().lower()
        if "spanish" in d or "español" in d or "espa" in d:
            sp.Voice = v
            return


class MotorSAPI:
    """Voz propia del asistente: SAPI de Windows, en su propio hilo (COM)."""

    nombre = "voz propia"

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
            except Exception:
                log.exception("Error de la voz SAPI")
                if operacion == "esperar":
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


class Voz:
    """Elige el motor según la configuración y recuerda lo último dicho."""

    def __init__(self, config):
        self.config = config
        self.nvda = MotorNVDA()
        self._sapi = None
        self.ultimo = ""

    @property
    def sapi(self):
        if self._sapi is None:
            self._sapi = MotorSAPI(self.config.get("voz", "voz_propia"),
                                   self.config.get("voz", "velocidad"))
        return self._sapi

    def motor(self):
        if self.config.get("voz", "motor") in ("auto", "nvda") and self.nvda.disponible():
            return self.nvda
        return self.sapi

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
            self.nvda.callar()
            if self._sapi is not None:
                self._sapi.callar()
        except Exception:
            log.exception("No se pudo callar")

    def aplicar_config(self):
        if self._sapi is not None:
            self._sapi.ajustar(self.config.get("voz", "voz_propia"),
                               self.config.get("voz", "velocidad"))

    def esperar(self, maximo=3.0):
        """Espera a que termine de hablar la voz propia (antes de cerrar)."""
        if self._sapi is not None:
            self._sapi.esperar(maximo)
