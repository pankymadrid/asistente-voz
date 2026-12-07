# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Escuchar: graba del micrófono mientras la tecla está apretada y transcribe
con Vosk, sin internet."""

import json
import logging
import queue
import threading
import time

from .configuracion import MODELO

log = logging.getLogger(__name__)

MAX_SEGUNDOS = 60  # tope de seguridad por si nunca se suelta la tecla


def listar_microfonos():
    """Nombres de los micrófonos, sin repetir (solo del sistema de audio principal)."""
    import sounddevice as sd

    try:
        api = sd.query_devices(kind="input")["hostapi"]
    except Exception:
        return []
    nombres = []
    for d in sd.query_devices():
        if d["max_input_channels"] > 0 and d["hostapi"] == api and d["name"] not in nombres:
            nombres.append(d["name"])
    return nombres


def _buscar_dispositivo(nombre):
    """Índice del micrófono con ese nombre, o None para el predeterminado."""
    if not nombre:
        return None
    import sounddevice as sd

    try:
        api = sd.query_devices(kind="input")["hostapi"]
        for i, d in enumerate(sd.query_devices()):
            if d["name"] == nombre and d["max_input_channels"] > 0 and d["hostapi"] == api:
                return i
    except Exception:
        log.exception("No se pudo buscar el micrófono")
    log.warning("No encontré el micrófono %r; uso el predeterminado", nombre)
    return None


class Oido:
    def __init__(self, modelo=MODELO):
        self.ruta_modelo = modelo
        self.modelo = None
        self.escuchando = False
        self._stream = None
        self._cola = None
        self._hilo = None
        self._texto = ""

    @property
    def listo(self):
        return self.modelo is not None

    def cargar(self):
        from vosk import Model, SetLogLevel

        SetLogLevel(-1)
        ruta = self.ruta_modelo
        modelo = Model(str(ruta))
        if ruta == self.ruta_modelo:  # si se cambió de idioma mientras cargaba, no sirve
            self.modelo = modelo

    def empezar(self, nombre_microfono=""):
        import sounddevice as sd
        from vosk import KaldiRecognizer

        dispositivo = _buscar_dispositivo(nombre_microfono)
        frecuencia = int(sd.query_devices(dispositivo, "input")["default_samplerate"])
        reconocedor = KaldiRecognizer(self.modelo, frecuencia)
        self._cola = queue.Queue()
        self._texto = ""
        cola = self._cola

        def recibir(datos, cuadros, tiempo, estado):
            cola.put(bytes(datos))

        self._stream = sd.RawInputStream(samplerate=frecuencia, blocksize=frecuencia // 5,
                                         dtype="int16", channels=1, device=dispositivo,
                                         callback=recibir)
        self._hilo = threading.Thread(target=self._procesar, args=(reconocedor, cola),
                                      daemon=True, name="vosk")
        self._hilo.start()
        self._stream.start()
        self.escuchando = True

    def _procesar(self, reconocedor, cola):
        partes = []
        inicio = time.time()
        while True:
            datos = cola.get()
            if datos is None:
                break
            if time.time() - inicio > MAX_SEGUNDOS:
                continue
            if reconocedor.AcceptWaveform(datos):
                partes.append(json.loads(reconocedor.Result()).get("text", ""))
        partes.append(json.loads(reconocedor.FinalResult()).get("text", ""))
        self._texto = " ".join(p for p in partes if p).strip()

    def _cerrar(self):
        self.escuchando = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                log.exception("Error al cerrar el micrófono")
            self._stream = None
        if self._cola is not None:
            self._cola.put(None)

    def terminar(self):
        """Deja de escuchar y devuelve el texto transcrito."""
        if not self.escuchando:
            return ""
        self._cerrar()
        if self._hilo is not None:
            self._hilo.join(timeout=15)
        return self._texto

    def cancelar(self):
        """Deja de escuchar y descarta lo escuchado."""
        if self.escuchando:
            self._cerrar()

    def transcribir_wav(self, ruta):
        """Transcribe un archivo .wav (sirve para pruebas sin micrófono)."""
        import wave

        from vosk import KaldiRecognizer

        with wave.open(str(ruta), "rb") as w:
            reconocedor = KaldiRecognizer(self.modelo, w.getframerate())
            partes = []
            while True:
                datos = w.readframes(4000)
                if not datos:
                    break
                if reconocedor.AcceptWaveform(datos):
                    partes.append(json.loads(reconocedor.Result()).get("text", ""))
            partes.append(json.loads(reconocedor.FinalResult()).get("text", ""))
        return " ".join(p for p in partes if p).strip()
