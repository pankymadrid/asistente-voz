# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Escuchar: graba del micrófono mientras la tecla está apretada y transcribe
con Vosk, sin internet.

0.2.10, ahorro de memoria: el modelo de voz (unos 100 MB) se puede cargar
recién al apretar la tecla para hablar ("bajo demanda"). Lo que se dice
mientras carga (algo más de un segundo) no se pierde: el micrófono ya está
grabando y el reconocimiento lo procesa apenas el modelo está listo. Tras unos
minutos sin uso, el modelo se descarga. Con la opción "Mantener el
reconocimiento cargado" se carga al iniciar y no se descarga nunca.

0.2.10: al_abrir y al_cerrar avisan cuándo se abre y se cierra el micrófono
(para bajar el volumen de los demás programas mientras escucha)."""

import gc
import json
import logging
import queue
import threading
import time
from pathlib import Path

from .configuracion import MODELO

log = logging.getLogger(__name__)

MAX_SEGUNDOS = 60  # tope de seguridad por si nunca se suelta la tecla
DESCARGAR_MINUTOS = 5  # bajo demanda: el modelo se descarga tras estos minutos sin uso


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
        # 0.2.10
        self.bajo_demanda = False          # el núcleo lo activa según la configuración
        self.minutos_descarga = DESCARGAR_MINUTOS
        self.error_carga = None            # texto del error si el modelo no se pudo cargar
        self.al_abrir = None               # se llama al abrir el micrófono
        self.al_cerrar = None              # se llama al cerrarlo
        self._candado_modelo = threading.Lock()
        self._descarga = None

    @property
    def listo(self):
        """True si se puede escuchar: el modelo está cargado o se puede cargar al hablar."""
        if self.modelo is not None:
            return True
        return self.bajo_demanda and self.error_carga is None and Path(self.ruta_modelo).is_dir()

    @property
    def cargado(self):
        return self.modelo is not None

    def cargar(self):
        from vosk import Model, SetLogLevel

        SetLogLevel(-1)
        with self._candado_modelo:
            if self.modelo is not None:
                return
            ruta = self.ruta_modelo
            inicio = time.perf_counter()
            modelo = Model(str(ruta))
            if ruta == self.ruta_modelo:  # si se cambió de idioma mientras cargaba, no sirve
                self.modelo = modelo
                self.error_carga = None
                log.info("Modelo de voz cargado en %.1f s", time.perf_counter() - inicio)

    def descargar(self):
        """Suelta el modelo de voz para liberar memoria (bajo demanda, tras unos minutos)."""
        with self._candado_modelo:
            if self.escuchando or self.modelo is None:
                return False
            self.modelo = None
        gc.collect()
        log.info("Modelo de voz descargado para ahorrar memoria")
        return True

    def _cancelar_descarga(self):
        descarga, self._descarga = self._descarga, None
        if descarga is not None:
            descarga.cancel()

    def _programar_descarga(self):
        self._cancelar_descarga()
        if not self.bajo_demanda or self.modelo is None:
            return
        self._descarga = threading.Timer(self.minutos_descarga * 60, self.descargar)
        self._descarga.daemon = True
        self._descarga.start()

    def empezar(self, nombre_microfono=""):
        import sounddevice as sd

        dispositivo = _buscar_dispositivo(nombre_microfono)
        frecuencia = int(sd.query_devices(dispositivo, "input")["default_samplerate"])
        self._cancelar_descarga()
        self._cola = queue.Queue()
        self._texto = ""
        cola = self._cola

        def recibir(datos, cuadros, tiempo, estado):
            cola.put(bytes(datos))

        self._stream = sd.RawInputStream(samplerate=frecuencia, blocksize=frecuencia // 5,
                                         dtype="int16", channels=1, device=dispositivo,
                                         callback=recibir)
        self._hilo = threading.Thread(target=self._procesar, args=(frecuencia, cola),
                                      daemon=True, name="vosk")
        self._hilo.start()
        self._stream.start()
        self.escuchando = True
        self._avisar(self.al_abrir)

    @staticmethod
    def _avisar(funcion):
        if funcion is not None:
            try:
                funcion()
            except Exception:
                log.exception("Error al avisar que se abrió o cerró el micrófono")

    def _reconocedor(self, frecuencia):
        """El reconocedor de Vosk; si el modelo no está, lo carga ahora (bajo demanda)."""
        from vosk import KaldiRecognizer

        if self.modelo is None:
            try:
                self.cargar()
            except Exception as e:
                log.exception("No se pudo cargar el modelo de voz")
                self.error_carga = str(e)
                return None
        modelo = self.modelo
        return KaldiRecognizer(modelo, frecuencia) if modelo is not None else None

    def _procesar(self, frecuencia, cola):
        reconocedor = self._reconocedor(frecuencia)
        if reconocedor is None:
            while cola.get() is not None:  # vacía lo grabado hasta que se suelte la tecla
                pass
            self._texto = ""
            return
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
        self._avisar(self.al_cerrar)

    def terminar(self):
        """Deja de escuchar y devuelve el texto transcrito."""
        if not self.escuchando:
            return ""
        self._cerrar()
        if self._hilo is not None:
            self._hilo.join(timeout=15)
        self._programar_descarga()
        return self._texto

    def cancelar(self):
        """Deja de escuchar y descarta lo escuchado."""
        if self.escuchando:
            self._cerrar()
            self._programar_descarga()

    def transcribir_wav(self, ruta):
        """Transcribe un archivo .wav (sirve para pruebas sin micrófono)."""
        import wave

        from vosk import KaldiRecognizer

        if self.modelo is None:
            self.cargar()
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
