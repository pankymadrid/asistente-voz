# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Sonidos de aviso: muy cortos, generados por el propio asistente.

Los sonidos se crean con matemática (ondas), así son libres y del proyecto.
Se guardan como archivos .wav y se tocan sin esperar, para no interrumpir
la detección de voz.
"""

import logging
import math
import struct
import sys
import wave

from .configuracion import carpeta_datos

log = logging.getLogger(__name__)

FRECUENCIA_MUESTREO = 22050
VERSION_SONIDOS = 1  # si cambia, se vuelven a generar

# Cada sonido es una lista de (frecuencia en Hz, duración en milisegundos).
# Frecuencia 0 = silencio.
NOTAS = {
    "empezar": [(660, 40), (880, 50)],
    "terminar": [(880, 40), (660, 50)],
    "ok": [(1046, 50)],
    "cancelar": [(523, 50), (392, 70)],
    "error": [(330, 60), (0, 30), (330, 60)],
    "pregunta": [(784, 45), (1046, 60)],
}

BANCOS = {
    # nombre: (multiplicador de frecuencia, armónicos [(número, intensidad)], volumen)
    "suave": (1.0, [(1, 1.0)], 0.30),
    "claro": (1.5, [(1, 1.0), (3, 0.30), (5, 0.12)], 0.25),
}


def _muestras(notas, multiplicador, armonicos, volumen):
    datos = bytearray()
    for frecuencia, ms in notas:
        n = int(FRECUENCIA_MUESTREO * ms / 1000)
        borde = max(1, int(FRECUENCIA_MUESTREO * 0.006))  # 6 ms de entrada/salida: sin chasquidos
        for i in range(n):
            if frecuencia == 0:
                valor = 0.0
            else:
                t = i / FRECUENCIA_MUESTREO
                valor = sum(peso * math.sin(2 * math.pi * frecuencia * multiplicador * k * t)
                            for k, peso in armonicos)
                valor /= sum(peso for _, peso in armonicos)
                envolvente = min(1.0, i / borde, (n - 1 - i) / borde)
                valor *= envolvente * volumen
            datos += struct.pack("<h", int(max(-1.0, min(1.0, valor)) * 32767))
    return bytes(datos)


def generar(carpeta):
    """Crea los archivos .wav de todos los bancos."""
    for banco, (mult, armonicos, volumen) in BANCOS.items():
        destino = carpeta / banco
        destino.mkdir(parents=True, exist_ok=True)
        for nombre, notas in NOTAS.items():
            with wave.open(str(destino / f"{nombre}.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(FRECUENCIA_MUESTREO)
                w.writeframes(_muestras(notas, mult, armonicos, volumen))
    (carpeta / "version.txt").write_text(str(VERSION_SONIDOS), encoding="utf-8")


class Sonidos:
    def __init__(self, config, carpeta=None):
        self.config = config
        self.carpeta = carpeta or carpeta_datos() / "sonidos"

    def preparar(self):
        version = self.carpeta / "version.txt"
        try:
            if version.read_text(encoding="utf-8").strip() == str(VERSION_SONIDOS):
                return
        except OSError:
            pass
        generar(self.carpeta)

    def archivo(self, nombre, banco=None):
        return self.carpeta / (banco or self.config.get("sonidos", "banco")) / f"{nombre}.wav"

    def tocar(self, nombre, banco=None):
        banco = banco or self.config.get("sonidos", "banco")
        if banco == "ninguno" or sys.platform != "win32":
            return
        import winsound

        try:
            winsound.PlaySound(str(self.archivo(nombre, banco)),
                               winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:
            log.exception("No se pudo tocar el sonido %s", nombre)
