# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Sonidos de aviso: muy cortos, para no interrumpir la detección de voz.

Banco por defecto: chasquidos de dedos.
  - Un chasquido: empieza a escuchar / orden simple hecha.
  - Dos chasquidos: orden importante hecha / pide confirmación.
  - Tres chasquidos: error, no entendió o canceló.
Cuántos chasquidos suena cada aviso se puede cambiar en la configuración.

Los chasquidos están en la carpeta sonidos/chasquidos del proyecto
(chasquido-1.wav, chasquido-2.wav y chasquido-3.wav). Los actuales son
provisorios, generados con Python por generar_chasquidos(); se pueden
reemplazar por grabaciones con el mismo nombre.

Los bancos "suaves" y "claros" son pitidos generados con matemática.
"""

import logging
import math
import random
import struct
import sys
import wave

from .configuracion import PROYECTO, carpeta_datos

log = logging.getLogger(__name__)

FRECUENCIA_MUESTREO = 22050
VERSION_SONIDOS = 2  # si cambia, se vuelven a generar los pitidos
CARPETA_CHASQUIDOS = PROYECTO / "sonidos" / "chasquidos"

# Los avisos que usa el asistente, en el orden en que se muestran en la configuración.
AVISOS = {
    "empezar": "Empieza a escuchar",
    "terminar": "Termina de escuchar",
    "ok": "Orden simple hecha",
    "importante": "Orden importante hecha",
    "pregunta": "Pide confirmación",
    "error": "Error o no entendió",
    "cancelar": "Cancelado",
}

# Cuántos chasquidos suena cada aviso por defecto: CHASQUIDOS_POR_DEFECTO en
# configuracion.py. "Termina de escuchar" no suena: enseguida suena el resultado
# y dos avisos seguidos se confundirían con "dos chasquidos".

# Pitidos: lista de (frecuencia en Hz, duración en milisegundos). Frecuencia 0 = silencio.
NOTAS = {
    "empezar": [(660, 40), (880, 50)],
    "terminar": [(880, 40), (660, 50)],
    "ok": [(1046, 50)],
    "importante": [(1046, 45), (0, 25), (1318, 55)],
    "cancelar": [(523, 50), (392, 70)],
    "error": [(330, 60), (0, 30), (330, 60)],
    "pregunta": [(784, 45), (1046, 60)],
}

BANCOS_PITIDOS = {
    # nombre: (multiplicador de frecuencia, armónicos [(número, intensidad)], volumen)
    "suave": (1.0, [(1, 1.0)], 0.30),
    "claro": (1.5, [(1, 1.0), (3, 0.30), (5, 0.12)], 0.25),
}


def _a_bytes(muestras):
    return b"".join(struct.pack("<h", int(max(-1.0, min(1.0, m)) * 32767)) for m in muestras)


def _guardar_wav(ruta, muestras):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FRECUENCIA_MUESTREO)
        w.writeframes(_a_bytes(muestras))


# ------------------------------------------------------------------ pitidos

def _pitido(notas, multiplicador, armonicos, volumen):
    muestras = []
    for frecuencia, ms in notas:
        n = int(FRECUENCIA_MUESTREO * ms / 1000)
        borde = max(1, int(FRECUENCIA_MUESTREO * 0.006))  # 6 ms de entrada/salida: sin chasquidos
        for i in range(n):
            if frecuencia == 0:
                muestras.append(0.0)
                continue
            t = i / FRECUENCIA_MUESTREO
            valor = sum(peso * math.sin(2 * math.pi * frecuencia * multiplicador * k * t)
                        for k, peso in armonicos)
            valor /= sum(peso for _, peso in armonicos)
            envolvente = min(1.0, i / borde, (n - 1 - i) / borde)
            muestras.append(valor * envolvente * volumen)
    return muestras


def generar_pitidos(carpeta):
    """Crea los archivos .wav de los bancos de pitidos."""
    for banco, (mult, armonicos, volumen) in BANCOS_PITIDOS.items():
        for nombre, notas in NOTAS.items():
            _guardar_wav(carpeta / banco / f"{nombre}.wav", _pitido(notas, mult, armonicos, volumen))
    (carpeta / "version.txt").write_text(str(VERSION_SONIDOS), encoding="utf-8")


# --------------------------------------------------------------- chasquidos

def _resonador(entrada, frecuencia, ancho):
    """Filtro que deja pasar un rango de frecuencias (da el "color" del chasquido)."""
    r = math.exp(-math.pi * ancho / FRECUENCIA_MUESTREO)
    a1 = -2 * r * math.cos(2 * math.pi * frecuencia / FRECUENCIA_MUESTREO)
    a2 = r * r
    salida, y1, y2 = [], 0.0, 0.0
    for x in entrada:
        y = (1 - r) * x - a1 * y1 - a2 * y2
        salida.append(y)
        y1, y2 = y, y1
    return salida


def _un_chasquido(semilla):
    """Un chasquido de dedos sintético de 35 ms: ruido con caída muy rápida, filtrado."""
    azar = random.Random(semilla)
    n = int(FRECUENCIA_MUESTREO * 0.035)
    ruido = [azar.uniform(-1, 1) * math.exp(-i / (FRECUENCIA_MUESTREO * 0.005)) for i in range(n)]
    brillo = _resonador(ruido, 2700, 900)
    cuerpo = _resonador(ruido, 1300, 500)
    mezcla = [b + 0.6 * c for b, c in zip(brillo, cuerpo)]
    # Golpe inicial de 1 ms: el "clic" de la yema contra la palma.
    for i in range(int(FRECUENCIA_MUESTREO * 0.001)):
        mezcla[i] += azar.uniform(-1, 1) * 0.15
    pico = max(abs(m) for m in mezcla) or 1.0
    return [m / pico * 0.7 for m in mezcla]


def chasquidos(cantidad, separacion_ms=75):
    """Muestras de 1, 2 o 3 chasquidos seguidos."""
    paso = int(FRECUENCIA_MUESTREO * separacion_ms / 1000)
    unos = [_un_chasquido(20261206 + k) for k in range(cantidad)]
    largo = paso * (cantidad - 1) + len(unos[-1])
    muestras = [0.0] * largo
    for k, uno in enumerate(unos):
        for i, m in enumerate(uno):
            muestras[k * paso + i] += m
    return muestras


def generar_chasquidos(carpeta=CARPETA_CHASQUIDOS):
    """Crea chasquido-1.wav, chasquido-2.wav y chasquido-3.wav (provisorios)."""
    for cantidad in (1, 2, 3):
        _guardar_wav(carpeta / f"chasquido-{cantidad}.wav", chasquidos(cantidad))


# ----------------------------------------------------------- canto provisorio

CARPETA_CANTO = PROYECTO / "sonidos" / "canto"
# Melodías originales y cortas, solo para marcar el lugar hasta que Panky grabe
# los fragmentos de verdad (ver sonidos/canto/LEEME.md). (frecuencia, ms); 0 = silencio.
MELODIAS_CANTO = {
    # canto-3: frase lenta, con vibrato, "de cantante romántico".
    "canto-3.wav": [(196, 380), (247, 380), (294, 600), (0, 120), (330, 380), (294, 380),
                    (247, 760), (0, 160), (220, 380), (247, 380), (196, 1100)],
    # canto-4: frase saltarina y rápida.
    "canto-4.wav": [(392, 180), (392, 180), (440, 180), (392, 180), (523, 360), (0, 90),
                    (494, 360), (0, 90), (392, 180), (392, 180), (440, 180), (392, 180),
                    (587, 360), (0, 90), (523, 600)],
}


def _melodia(notas, vibrato=0.0):
    muestras = []
    fase = 0.0
    for frecuencia, ms in notas:
        n = int(FRECUENCIA_MUESTREO * ms / 1000)
        borde = max(1, int(FRECUENCIA_MUESTREO * 0.02))
        for i in range(n):
            if frecuencia == 0:
                muestras.append(0.0)
                continue
            t = i / FRECUENCIA_MUESTREO
            f = frecuencia * (1 + vibrato * math.sin(2 * math.pi * 5.5 * t))
            fase += 2 * math.pi * f / FRECUENCIA_MUESTREO
            valor = math.sin(fase) + 0.35 * math.sin(2 * fase) + 0.15 * math.sin(3 * fase)
            envolvente = min(1.0, i / borde, (n - 1 - i) / borde)
            muestras.append(valor / 1.5 * envolvente * 0.45)
    return muestras


def generar_canto(carpeta=CARPETA_CANTO):
    """Crea canto-3.wav y canto-4.wav provisorios, si no existen (no pisa grabaciones)."""
    for nombre, notas in MELODIAS_CANTO.items():
        ruta = carpeta / nombre
        if not ruta.exists():
            _guardar_wav(ruta, _melodia(notas, vibrato=0.012 if nombre == "canto-3.wav" else 0.0))


# -------------------------------------------------------------------- tocar

class Sonidos:
    def __init__(self, config, carpeta=None, carpeta_chasquidos=None):
        self.config = config
        self.carpeta = carpeta or carpeta_datos() / "sonidos"
        self.carpeta_chasquidos = carpeta_chasquidos or CARPETA_CHASQUIDOS

    def preparar(self):
        if not all((self.carpeta_chasquidos / f"chasquido-{n}.wav").exists() for n in (1, 2, 3)):
            generar_chasquidos(self.carpeta_chasquidos)
        try:
            generar_canto()
        except OSError:
            log.warning("No se pudieron crear los audios provisorios del canto")
        version = self.carpeta / "version.txt"
        try:
            if version.read_text(encoding="utf-8").strip() == str(VERSION_SONIDOS):
                return
        except OSError:
            pass
        generar_pitidos(self.carpeta)

    def cantidad_chasquidos(self, aviso):
        return int(self.config.get("sonidos", f"chasquidos_{aviso}"))

    def archivo(self, aviso, banco=None):
        """Archivo que suena para un aviso, o None si no suena nada."""
        banco = banco or self.config.get("sonidos", "banco")
        if banco == "ninguno":
            return None
        if banco == "chasquidos":
            cantidad = self.cantidad_chasquidos(aviso)
            return self.archivo_chasquidos(cantidad) if cantidad else None
        return self.carpeta / banco / f"{aviso}.wav"

    def archivo_chasquidos(self, cantidad):
        return self.carpeta_chasquidos / f"chasquido-{cantidad}.wav"

    def tocar(self, aviso, banco=None):
        self._tocar_archivo(self.archivo(aviso, banco))

    def tocar_chasquidos(self, cantidad):
        if cantidad:
            self._tocar_archivo(self.archivo_chasquidos(cantidad))

    def tocar_archivo(self, ruta):
        """Toca un archivo .wav cualquiera (por ejemplo, el canto), sin esperar."""
        if ruta is not None and ruta.exists():
            self._tocar_archivo(ruta)
        else:
            log.warning("No existe el audio %s", ruta)

    def _tocar_archivo(self, ruta):
        if ruta is None:
            return
        if sys.platform != "win32":
            # Linux (sin probar todavía): PulseAudio/PipeWire o ALSA.
            import shutil
            import subprocess

            programa = shutil.which("paplay") or shutil.which("aplay")
            if programa:
                subprocess.Popen([programa, str(ruta)], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            return
        import winsound

        try:
            winsound.PlaySound(str(ruta),
                               winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:
            log.exception("No se pudo tocar %s", ruta)
