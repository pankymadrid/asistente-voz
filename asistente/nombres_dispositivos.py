# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.8: nombres simples para micrófonos y salidas de sonido.

En vez de "Varios micrófonos (Realtek High Definition Audio)" se dice
"1, micrófono del notebook". El nombre técnico solo si se pide ("nombre
completo del 2"). Se cambia por número ("cambia al micrófono 2") y se pueden
poner apodos propios ("llama mi micrófono al micrófono 2"), que se guardan en
apodos_dispositivos.json, en la carpeta de datos.
"""

import json
import logging
import re

from .configuracion import carpeta_datos
from .entender import normalizar

log = logging.getLogger(__name__)

ARCHIVO_APODOS = "apodos_dispositivos.json"
ENTRADA, SALIDA = "entrada", "salida"

# (palabras del nombre técnico, nombre en español, nombre en inglés). Gana la primera.
REGLAS_ENTRADA = [
    (("sound mapper", "asignador de sonido"), "micrófono predeterminado de Windows", "Windows default microphone"),
    (("mezcla estéreo", "mezcla estereo", "stereo mix", "what u hear"),
     "lo que suena en el computador (mezcla estéreo)", "what the computer plays (stereo mix)"),
    (("bluetooth", "hands-free", "manos libres", "headset", "airpods", "buds", "auricular"),
     "micrófono de los audífonos", "headset microphone"),
    (("usb",), "micrófono USB", "USB microphone"),
    (("front panel", "panel frontal", "delanter"), "micrófono de la entrada delantera", "front panel microphone"),
    (("webcam", "camera", "cámara", "camara", "c920", "c270"), "micrófono de la cámara", "camera microphone"),
    (("line in", "entrada de línea", "línea", "linea"), "entrada de línea", "line in"),
    (("array", "varios micrófonos", "varios microfonos", "internal", "interno", "realtek", "conexant",
      "intel", "micrófono", "microfono", "microphone"), "micrófono del notebook", "built-in microphone"),
]
REGLAS_SALIDA = [
    (("sound mapper", "asignador de sonido", "controlador primario"),
     "salida predeterminada de Windows", "Windows default output"),
    (("hdmi", "displayport", "hisense", "samsung", "lg tv", "sony", "philips", "tcl", "nvidia high definition",
      "amd high definition", "tv", "televisor"), "sonido del televisor o pantalla", "TV or monitor sound"),
    (("bluetooth", "airpods", "buds", "headset", "hands-free", "manos libres"),
     "audífonos Bluetooth", "Bluetooth headphones"),
    (("usb",), "salida USB", "USB output"),
    (("altavoz/auricular", "speakers/headphones", "speaker/hp"),
     "parlantes o audífonos del computador", "computer speakers or headphones"),
    (("2nd output", "2.ª salida", "segunda salida"), "audífonos, segunda salida", "headphones, second output"),
    (("headphone", "auricular", "audífono", "audifono"),
     "audífonos", "headphones"),
    (("speaker", "altavoz", "parlante", "realtek", "conexant", "intel"),
     "parlantes del computador", "computer speakers"),
]
NUMEROS = {"uno": 1, "una": 1, "primero": 1, "primera": 1, "dos": 2, "segundo": 2, "segunda": 2,
           "tres": 3, "tercero": 3, "tercera": 3, "cuatro": 4, "cuarto": 4, "cuarta": 4,
           "cinco": 5, "quinto": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
           "one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3, "four": 4,
           "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def nombre_corto(tecnico, flujo=ENTRADA, idioma="es"):
    """Nombre comprensible deducido del nombre técnico."""
    minus = tecnico.lower()
    audifonos = any(p in minus for p in ("audífono", "audifono", "headphone", "auricular", "headset"))
    if flujo == SALIDA and "usb" in minus and audifonos:
        return "USB headphones" if idioma == "en" else "audífonos USB"
    for palabras, es, en in (REGLAS_ENTRADA if flujo == ENTRADA else REGLAS_SALIDA):
        if any(p in minus for p in palabras):
            return en if idioma == "en" else es
    if flujo == ENTRADA:
        return "microphone" if idioma == "en" else "micrófono"
    return "sound output" if idioma == "en" else "salida de sonido"


class Apodos:
    """Apodos propios: {"entrada": {nombre técnico: apodo}, "salida": {...}}."""

    def __init__(self, carpeta=None):
        self.archivo = (carpeta or carpeta_datos()) / ARCHIVO_APODOS
        self.datos = {ENTRADA: {}, SALIDA: {}}
        try:
            leido = json.loads(self.archivo.read_text(encoding="utf-8"))
            for flujo in (ENTRADA, SALIDA):
                self.datos[flujo].update({str(k): str(v) for k, v in leido.get(flujo, {}).items()})
        except (OSError, ValueError, AttributeError):
            pass

    def de(self, flujo, tecnico):
        return self.datos[flujo].get(tecnico)

    def poner(self, flujo, tecnico, apodo):
        self.datos[flujo][tecnico] = apodo
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        self.archivo.write_text(json.dumps(self.datos, ensure_ascii=False, indent=1), encoding="utf-8")


def nombres_simples(tecnicos, flujo=ENTRADA, idioma="es", apodos=None):
    """[(número, nombre simple, nombre técnico)]. Si dos quedan iguales, se les agrega
    un número ("micrófono USB 2")."""
    resultado, vistos = [], {}
    for i, tecnico in enumerate(tecnicos, 1):
        nombre = (apodos.de(flujo, tecnico) if apodos else None) or nombre_corto(tecnico, flujo, idioma)
        vistos[nombre] = vistos.get(nombre, 0) + 1
        if vistos[nombre] > 1:
            nombre = f"{nombre} {vistos[nombre]}"
        resultado.append((i, nombre, tecnico))
    return resultado


def frase_lista(simples):
    """'1, micrófono del notebook; 2, micrófono USB'."""
    return "; ".join(f"{n}, {nombre}" for n, nombre, _ in simples)


def numero_pedido(texto):
    """El número de 'el 2', 'número dos', 'micrófono 3' o 'la primera', o None."""
    for palabra in normalizar(texto).split():
        if palabra.isdigit():
            return int(palabra)
        if palabra in NUMEROS:
            return NUMEROS[palabra]
    return None


QUITAR = re.compile(r"\b(el|la|los|las|al|del|de|numero|número|micrófono|microfono|microphone|mic|"
                    r"salida|output|sonido|sound|the|number|of)\b")


def buscar(texto, simples):
    """El (número, nombre simple, técnico) pedido por número, apodo o nombre; o None."""
    numero = numero_pedido(texto)
    if numero is not None:
        for fila in simples:
            if fila[0] == numero:
                return fila
        return None
    buscado = " ".join(QUITAR.sub(" ", normalizar(texto)).split())
    if not buscado:
        return None
    for fila in simples:
        if normalizar(fila[1]) == buscado or buscado in normalizar(fila[1]).split():
            return fila
    for fila in simples:
        if buscado in normalizar(fila[1]) or buscado in normalizar(fila[2]):
            return fila
    return None


def separar_apodo(texto):
    """"'mi micrófono' al micrófono 2" -> ("mi micrófono", "micrófono 2", flujo) o None."""
    limpio = texto.strip().strip("\"'“”«»")
    m = re.match(r"^\s*[\"'“«]?(.+?)[\"'”»]?\s+(?:al|a la|a el|to)\s+(.+)$", limpio, re.IGNORECASE)
    if not m:
        return None
    apodo, destino = m.group(1).strip(" \"'“”«»"), m.group(2).strip()
    n = normalizar(destino)
    flujo = SALIDA if ("salida" in n or "output" in n) else ENTRADA
    return apodo, destino, flujo
