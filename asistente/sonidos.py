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

0.2.8: banco "identificables", un sonido distinto para cada tipo de aviso (ver
IDENTIFICABLES y sonidos.md). Los chasquidos siguen siendo los de fábrica.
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
VERSION_SONIDOS = 4  # si cambia, se vuelven a generar los pitidos (3: identificables, 0.2.8; 4: cambio de dispositivo, 0.2.9)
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


# ------------------------------------------------------- identificables (0.2.8)

# Juego de sonidos originales (CC0, generados aquí), uno por cada tipo de aviso,
# pensado para aprenderlo de memoria:
#   tonos que suben = empezar o abrir; tonos que bajan = terminar o cerrar;
#   dos notas alegres = éxito; una nota grave = error; un clic suave = cambio pequeño.
# Con los chasquidos (de fábrica), los 7 avisos de siempre siguen siendo chasquidos y
# estos suenan solo en los avisos nuevos (sin internet, abrir y cerrar ventana,
# dictado, autocorrección, búsquedas y agenda). Con el banco "identificables" suenan todos.
IDENTIFICABLES = {
    "empezar": "Empieza a escuchar: un tono corto que sube.",
    "terminar": "Terminó de escuchar: un tono corto que baja.",
    "ok": "Orden hecha: dos notas alegres que suben.",
    "importante": "Orden importante hecha: tres notas alegres que suben.",
    "pregunta": "Pide confirmación: dos notas, la segunda alta y más larga, como una pregunta.",
    "cancelar": "Cancelado: dos notas suaves que bajan.",
    "error": "Error o no entendió: una sola nota grave.",
    "sin_internet": "Sin internet: una nota grave que tiembla.",
    "abrir_ventana": "Se abre una ventana o la consola: un soplido que sube.",
    "cerrar_ventana": "Se cierra una ventana: un soplido que baja.",
    "dictado": "Dictado escrito: tres teclazos rápidos.",
    "autocorreccion": "Autocorrección hecha: un clic suave.",
    "busqueda_si": "Búsqueda con resultados: dos campanitas que suben.",
    "busqueda_no": "Búsqueda sin resultados: una campanita y una nota grave.",
    "agenda": "Aviso de la agenda: un timbre de dos tonos, largo.",
    # 0.2.9: Control derecho + M y Control derecho + F9.
    "cambio_dispositivo": "Cambio de micrófono o de salida de sonido: un clic y dos notas que se alternan.",
}
# Avisos nuevos de 0.2.8 que no existen en los chasquidos ni en los pitidos.
AVISOS_NUEVOS = [a for a in IDENTIFICABLES if a not in AVISOS]
# 0.2.10: sonidos que solo acompañan (la voz ya dice el resultado); el modo liviano los apaga.
SONIDOS_DE_TRABAJO = {"abrir_ventana", "cerrar_ventana", "busqueda_si", "busqueda_no"}


def _tono(f_inicio, f_fin, ms, volumen=0.3, armonicos=((1, 1.0),), caida=None, temblor=0.0):
    """Una nota (o un barrido de f_inicio a f_fin), con caída opcional y temblor."""
    n = int(FRECUENCIA_MUESTREO * ms / 1000)
    borde = max(1, int(FRECUENCIA_MUESTREO * 0.005))
    fase, muestras = 0.0, []
    total = sum(p for _, p in armonicos)
    for i in range(n):
        avance = i / max(1, n - 1)
        f = f_inicio * (f_fin / f_inicio) ** avance
        fase += 2 * math.pi * f / FRECUENCIA_MUESTREO
        valor = sum(p * math.sin(k * fase) for k, p in armonicos) / total
        envolvente = min(1.0, i / borde, (n - 1 - i) / borde)
        if caida:
            envolvente *= math.exp(-i / (FRECUENCIA_MUESTREO * caida))
        if temblor:
            envolvente *= 1 - temblor * (0.5 + 0.5 * math.sin(2 * math.pi * 18 * i / FRECUENCIA_MUESTREO))
        muestras.append(valor * envolvente * volumen)
    return muestras


def _silencio(ms):
    return [0.0] * int(FRECUENCIA_MUESTREO * ms / 1000)


def _soplido(f_inicio, f_fin, ms, volumen=0.35, semilla=7):
    """Ruido filtrado cuya altura sube o baja (un "fiu")."""
    azar = random.Random(semilla)
    n = int(FRECUENCIA_MUESTREO * ms / 1000)
    r = 0.985
    salida, y1, y2 = [], 0.0, 0.0
    for i in range(n):
        avance = i / max(1, n - 1)
        f = f_inicio * (f_fin / f_inicio) ** avance
        a1 = -2 * r * math.cos(2 * math.pi * f / FRECUENCIA_MUESTREO)
        x = azar.uniform(-1, 1)
        y = (1 - r) * x - a1 * y1 - r * r * y2
        y1, y2 = y, y1
        envolvente = math.sin(math.pi * avance)  # entra y sale suave
        salida.append(y * envolvente)
    pico = max(abs(m) for m in salida) or 1.0
    return [m / pico * volumen for m in salida]


def _clic(volumen=0.35, semilla=3, frecuencia=2400):
    azar = random.Random(semilla)
    n = int(FRECUENCIA_MUESTREO * 0.012)
    ruido = [azar.uniform(-1, 1) * math.exp(-i / (FRECUENCIA_MUESTREO * 0.0015)) for i in range(n)]
    filtrado = _resonador(ruido, frecuencia, 1200)
    pico = max(abs(m) for m in filtrado) or 1.0
    return [m / pico * volumen for m in filtrado]


CAMPANA = ((1, 1.0), (2, 0.4), (3, 0.15))
REDONDO = ((1, 1.0), (2, 0.25))
GRAVE = ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15))


def muestras_identificable(nombre):
    """Las muestras del sonido identificable 'nombre'."""
    if nombre == "empezar":
        return _tono(520, 1040, 110, 0.3, REDONDO)
    if nombre == "terminar":
        return _tono(1040, 520, 110, 0.3, REDONDO)
    if nombre == "ok":  # do y mi
        return _tono(1046, 1046, 70, 0.3, CAMPANA, caida=0.08) + _tono(1318, 1318, 110, 0.3, CAMPANA, caida=0.09)
    if nombre == "importante":  # do, mi y sol
        return (_tono(1046, 1046, 65, 0.3, CAMPANA, caida=0.08) + _tono(1318, 1318, 65, 0.3, CAMPANA, caida=0.08)
                + _tono(1568, 1568, 150, 0.3, CAMPANA, caida=0.12))
    if nombre == "pregunta":  # sol y re, con la voz que sube al final
        return _tono(784, 784, 80, 0.28, REDONDO) + _silencio(20) + _tono(1100, 1250, 170, 0.28, REDONDO)
    if nombre == "cancelar":  # mi y do, suaves
        return _tono(659, 659, 80, 0.25, REDONDO) + _tono(523, 523, 120, 0.22, REDONDO, caida=0.12)
    if nombre == "error":  # una nota grave
        return _tono(196, 196, 230, 0.4, GRAVE, caida=0.25)
    if nombre == "sin_internet":  # grave que tiembla
        return _tono(220, 185, 420, 0.38, GRAVE, temblor=0.8)
    if nombre == "abrir_ventana":
        return _soplido(500, 2600, 170, 0.32)
    if nombre == "cerrar_ventana":
        return _soplido(2600, 500, 170, 0.32)
    if nombre == "dictado":  # tres teclazos
        return (_clic(0.4, 11, 1800) + _silencio(45) + _clic(0.4, 12, 2000) + _silencio(45)
                + _clic(0.4, 13, 1700))
    if nombre == "autocorreccion":  # un clic suave
        return _clic(0.25, 5, 3000)
    if nombre == "busqueda_si":  # dos campanitas que suben
        return _tono(1568, 1568, 120, 0.22, CAMPANA, caida=0.07) + _tono(2093, 2093, 220, 0.22, CAMPANA, caida=0.1)
    if nombre == "busqueda_no":  # campanita y nota grave
        return _tono(1568, 1568, 120, 0.22, CAMPANA, caida=0.07) + _silencio(30) + _tono(262, 262, 220, 0.32, GRAVE,
                                                                                         caida=0.2)
    if nombre == "agenda":  # timbre de dos tonos, largo
        return (_tono(1318, 1318, 380, 0.3, CAMPANA, caida=0.35) + _tono(1046, 1046, 600, 0.3, CAMPANA, caida=0.45))
    if nombre == "cambio_dispositivo":  # un clic (enchufar) y dos notas que se alternan
        return (_clic(0.35, 21, 2400) + _silencio(30) + _tono(880, 880, 70, 0.26, REDONDO)
                + _tono(660, 660, 70, 0.26, REDONDO) + _tono(880, 880, 110, 0.26, REDONDO, caida=0.1))
    raise KeyError(nombre)


def generar_identificables(carpeta):
    for nombre in IDENTIFICABLES:
        _guardar_wav(carpeta / "identificables" / f"{nombre}.wav", muestras_identificable(nombre))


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
    generar_identificables(carpeta)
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
        if aviso in SONIDOS_DE_TRABAJO and self._liviano():
            return None  # 0.2.10: el modo liviano apaga los sonidos que solo acompañan
        if aviso in AVISOS_NUEVOS:  # 0.2.8: estos solo existen como identificables
            if banco != "identificables" and not self.config.get("sonidos", "identificables"):
                return None
            banco = "identificables"
        if banco == "identificables":
            return self.carpeta / "identificables" / f"{aviso}.wav"
        if banco == "chasquidos":
            cantidad = self.cantidad_chasquidos(aviso)
            return self.archivo_chasquidos(cantidad) if cantidad else None
        return self.carpeta / banco / f"{aviso}.wav"

    def _liviano(self):
        try:
            return bool(self.config.get("rendimiento", "liviano"))
        except (KeyError, AttributeError):
            return False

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
