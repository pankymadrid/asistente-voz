# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Confirmar que el micrófono funciona (pendiente de version-0.2.md).

- Medidores: miden cuánto sonido llega a cada micrófono, para el punto que se
  ilumina en la ventana de configuración.
- Prueba hablada: se habla unos segundos y el asistente dice "Te escucho bien",
  "Te escucho muy bajo" o "No llega sonido de este micrófono".
- Probar: escucharse a uno mismo por los audífonos unos segundos.
- Tono (opción avanzada): un tono suave que sube y baja con el volumen de la
  voz, como los pitidos de progreso de NVDA.
"""

import logging
import math
import threading
import time

log = logging.getLogger(__name__)

# Nivel = pico de la señal entre 0 y 1.
NIVEL_SIN_SONIDO = 0.004
NIVEL_BAJO = 0.05
NIVEL_ECO = 0.15  # 0.2.8: si mientras habla Kuruf el micrófono capta más que esto, hay eco o ruido

TEXTO_BIEN = "Te escucho bien."
TEXTO_BAJO = "Te escucho muy bajo. Acércate al micrófono o sube su volumen."
TEXTO_NADA = "No llega sonido de este micrófono."


def clasificar(nivel):
    """'nada', 'bajo' o 'bien' según el nivel máximo medido (0 a 1)."""
    if nivel < NIVEL_SIN_SONIDO:
        return "nada"
    if nivel < NIVEL_BAJO:
        return "bajo"
    return "bien"


FRASES = {"nada": TEXTO_NADA, "bajo": TEXTO_BAJO, "bien": TEXTO_BIEN}


def _dispositivo(nombre):
    from .escuchar import _buscar_dispositivo

    return _buscar_dispositivo(nombre)


class Medidor:
    """Mide el nivel de un micrófono mientras está abierto."""

    def __init__(self, nombre=""):
        self.nombre = nombre
        self.nivel = 0.0       # nivel reciente (baja de a poco)
        self.maximo = 0.0      # máximo desde reiniciar_maximo()
        self.error = None
        self._stream = None

    def abrir(self):
        import numpy as np
        import sounddevice as sd

        def recibir(datos, cuadros, tiempo, estado):
            pico = float(np.max(np.abs(datos))) if len(datos) else 0.0
            self.nivel = max(pico, self.nivel * 0.7)
            self.maximo = max(self.maximo, pico)

        try:
            dispositivo = _dispositivo(self.nombre)
            frecuencia = int(sd.query_devices(dispositivo, "input")["default_samplerate"])
            self._stream = sd.InputStream(device=dispositivo, channels=1, samplerate=frecuencia,
                                          blocksize=frecuencia // 20, dtype="float32",
                                          callback=recibir)
            self._stream.start()
        except Exception as e:
            log.warning("No se pudo abrir el micrófono %r: %s", self.nombre, e)
            self.error = str(e)
            self._stream = None
        return self._stream is not None

    def reiniciar_maximo(self):
        self.maximo = 0.0

    def cerrar(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                log.exception("Error al cerrar el medidor")
            self._stream = None


class Tono:
    """Tono suave cuya altura sigue al nivel de un medidor."""

    def __init__(self, medidor):
        self.medidor = medidor
        self._stream = None
        self._fase = 0.0

    def abrir(self):
        import numpy as np
        import sounddevice as sd

        frecuencia = 22050

        def tocar(salida, cuadros, tiempo, estado):
            nivel = min(1.0, self.medidor.nivel / 0.3)
            hz = 220 + 660 * nivel  # de 220 Hz (silencio) a 880 Hz (voz fuerte)
            paso = 2 * math.pi * hz / frecuencia
            fases = self._fase + paso * np.arange(1, cuadros + 1)
            salida[:, 0] = 0.08 * np.sin(fases)
            self._fase = float(fases[-1] % (2 * math.pi))

        try:
            self._stream = sd.OutputStream(channels=1, samplerate=frecuencia, dtype="float32",
                                           callback=tocar)
            self._stream.start()
        except Exception:
            log.exception("No se pudo tocar el tono")
            self._stream = None

    def cerrar(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None


def se_puede_abrir(nombre):
    """0.2.8: True si el micrófono se puede abrir (se abre y se cierra al tiro)."""
    medidor = Medidor(nombre)
    try:
        return medidor.abrir()
    except Exception:
        log.exception("Error al probar el micrófono %r", nombre)
        return False
    finally:
        medidor.cerrar()


def prueba_hablada(nombre, segundos=3.0, espera=1.5, tono=False, cancelado=None):
    """Mide el micrófono unos segundos y devuelve 'nada', 'bajo' o 'bien'.

    'espera' deja que termine de hablar el aviso "habla unos segundos"
    para no medir la voz del asistente.
    """
    medidor = Medidor(nombre)
    if not medidor.abrir():
        return "nada"
    t = None
    atenuador = _atenuador()
    atenuador.bajar()  # 0.2.10: los demás programas bajan mientras se prueba
    try:
        time.sleep(espera)
        medidor.reiniciar_maximo()
        if tono:
            t = Tono(medidor)
            t.abrir()
        fin = time.time() + segundos
        while time.time() < fin:
            if cancelado is not None and cancelado.is_set():
                break
            time.sleep(0.05)
        return clasificar(medidor.maximo)
    finally:
        if t is not None:
            t.cerrar()
        medidor.cerrar()
        atenuador.subir()


def _atenuador():
    from . import atenuar

    return atenuar.global_()


def escucharse(nombre, segundos=5.0, cancelado=None):
    """Botón "Probar": lo que entra por el micrófono sale por los audífonos.

    Devuelve None si todo anduvo bien, o un texto con el problema.
    """
    import queue

    import sounddevice as sd

    try:
        dispositivo = _dispositivo(nombre)
        frecuencia = int(sd.query_devices(dispositivo, "input")["default_samplerate"])
    except Exception as e:
        return f"No pude abrir el micrófono: {e}"
    cola = queue.Queue(maxsize=50)

    def entrar(datos, cuadros, tiempo, estado):
        try:
            cola.put_nowait(datos.copy())
        except queue.Full:
            pass

    pendiente = []

    def salir(salida, cuadros, tiempo, estado):
        import numpy as np

        while sum(len(p) for p in pendiente) < cuadros:
            try:
                pendiente.append(cola.get_nowait())
            except queue.Empty:
                break
        datos = np.concatenate(pendiente) if pendiente else np.zeros((0, 1), dtype="float32")
        n = min(cuadros, len(datos))
        salida[:n] = datos[:n]
        salida[n:] = 0
        pendiente.clear()
        if len(datos) > n:
            pendiente.append(datos[n:])

    entrada = salida_stream = None
    atenuador = _atenuador()
    atenuador.bajar()  # 0.2.10: los demás programas bajan mientras te escuchas
    try:
        entrada = sd.InputStream(device=dispositivo, channels=1, samplerate=frecuencia,
                                 dtype="float32", blocksize=frecuencia // 50, callback=entrar)
        salida_stream = sd.OutputStream(channels=1, samplerate=frecuencia, dtype="float32",
                                        blocksize=frecuencia // 50, callback=salir)
        entrada.start()
        salida_stream.start()
        fin = time.time() + segundos
        while time.time() < fin and not (cancelado is not None and cancelado.is_set()):
            time.sleep(0.05)
        return None
    except Exception as e:
        log.exception("No se pudo hacer la prueba de escucharse")
        return f"No pude hacer la prueba: {e}"
    finally:
        for s in (entrada, salida_stream):
            if s is not None:
                try:
                    s.stop()
                    s.close()
                except Exception:
                    pass
        atenuador.subir()


def en_hilo(funcion, *args, al_terminar=None, **kwargs):
    """Corre una prueba en segundo plano y llama a al_terminar(resultado)."""
    def correr():
        try:
            r = funcion(*args, **kwargs)
        except Exception:
            log.exception("Error en la prueba del micrófono")
            r = None
        if al_terminar is not None:
            al_terminar(r)

    hilo = threading.Thread(target=correr, daemon=True, name="prueba-microfono")
    hilo.start()
    return hilo
