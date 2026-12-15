# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.10: abrir lugares comunes del sistema.

"abre el panel de control", "ir a descargas", "muéstrame la papelera", "ve a la
configuración de sonido"... La tabla está en lugares.ini (carpeta del
programa): cada lugar dice qué abre en Windows, en Linux con Cinnamon y en
Linux con XFCE. Si en Linux no existe igual, Kuruf lo dice con una nota y abre
el más parecido ("En Linux no hay panel de control; abro la configuración del
sistema").

Nunca abre nada como administrador: los programas se abren como los abre la
persona, con sus permisos normales.
"""

import configparser
import logging
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field

from .configuracion import PROYECTO
from .entender import normalizar

log = logging.getLogger(__name__)

ARCHIVO = PROYECTO / "lugares.ini"
EN_WINDOWS = sys.platform == "win32"
SOBRAN = {"el", "la", "los", "las", "de", "del", "mi", "mis", "a", "al", "en", "the", "my", "of", "to",
          "por", "favor", "please", "porfa"}
# Verbos para pedir un lugar (normalizados). "abre" lo atiende la orden "abrir" de siempre.
VERBOS = ["ir a", "ir al", "ve a", "ve al", "vamos a", "vamos al", "anda a", "anda al", "llevame a",
          "llevame al", "muestrame", "muestrame el", "muestrame la", "muestra", "mostrar", "mostrame",
          "ensename", "abre", "abrir", "abreme", "abri",
          "go to", "show me", "show", "take me to", "open"]


@dataclass
class Lugar:
    clave: str
    nombres: dict = field(default_factory=dict)   # idioma -> [nombres]
    acciones: dict = field(default_factory=dict)  # sistema -> texto (windows, cinnamon, xfce)
    notas: dict = field(default_factory=dict)     # "nota", "nota_en", "nota_xfce"...

    def nombre(self, idioma="es"):
        lista = self.nombres.get(idioma) or self.nombres.get("es") or [self.clave]
        return lista[0]

    def nota(self, escritorio, idioma="es"):
        """La nota de Linux: la propia del escritorio (nota_xfce) o la general (nota)."""
        sufijo = "_en" if idioma == "en" else ""
        for clave in (f"nota_{escritorio}{sufijo}", f"nota{sufijo}"):
            if self.notas.get(clave):
                return self.notas[clave]
        return ""


def clave_comparar(texto):
    """'la configuración del Sonido' -> 'configuracion sonido'."""
    return " ".join(p for p in normalizar(texto).split() if p not in SOBRAN)


_tabla = {"marca": None, "lugares": []}


def cargar(archivo=None):
    """Los lugares de lugares.ini (se vuelve a leer solo si cambió)."""
    archivo = archivo or ARCHIVO
    try:
        marca = (str(archivo), archivo.stat().st_mtime)
    except OSError:
        log.error("No existe %s", archivo)
        return []
    if _tabla["marca"] == marca:
        return _tabla["lugares"]
    cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cp.optionxform = str
    try:
        cp.read(archivo, encoding="utf-8-sig")
    except configparser.Error:
        log.exception("lugares.ini tiene un error; sigo con los lugares anteriores")
        return _tabla["lugares"]
    lugares = []
    for seccion in cp.sections():
        s = cp[seccion]
        lugar = Lugar(seccion)
        for idioma in ("es", "en"):
            lugar.nombres[idioma] = [n.strip() for n in s.get(idioma, "").split("|") if n.strip()]
        for sistema in ("windows", "cinnamon", "xfce", "mate", "linux"):
            if s.get(sistema, "").strip():
                lugar.acciones[sistema] = s.get(sistema).strip()
        lugar.notas = {k: v.strip() for k, v in s.items() if k.startswith("nota")}
        lugares.append(lugar)
    _tabla.update(marca=marca, lugares=lugares)
    return lugares


def buscar(texto, idioma="es", lugares=None):
    """El Lugar que se llama así (sin importar artículos ni tildes), o None."""
    buscado = clave_comparar(texto)
    if not buscado:
        return None
    lugares = cargar() if lugares is None else lugares
    for idiomas in ((idioma,), ("es", "en")):  # primero el idioma elegido, después el otro
        for lugar in lugares:
            for i in idiomas:
                if any(clave_comparar(n) == buscado for n in lugar.nombres.get(i, [])):
                    return lugar
    return None


def separar_verbo(texto):
    """'ve a la papelera' -> 'la papelera' (o None si no empieza con un verbo de lugar)."""
    n = normalizar(texto)
    for verbo in sorted(VERBOS, key=len, reverse=True):
        if n == verbo:
            return None
        if n.startswith(verbo + " "):
            return n[len(verbo) + 1:]
    return None


def es_pedido(texto, idioma=None):
    """Detector para entender.py: True si es "ir a" (o muéstrame...) y un lugar conocido."""
    from . import textos

    resto = separar_verbo(texto)
    return bool(resto) and buscar(resto, idioma or textos.actual()) is not None


# ================================================================ qué hace en este sistema

def escritorio():
    """'windows', 'mate', 'xfce' o 'cinnamon' (0.2.11: MATE, el escritorio del equipo de Panky)."""
    if EN_WINDOWS:
        return "windows"
    actual = (os.environ.get("XDG_CURRENT_DESKTOP", "") + ":" + os.environ.get("DESKTOP_SESSION", "")).lower()
    if "mate" in actual.replace(":", " ").split() or actual.startswith("mate"):
        return "mate"
    return "xfce" if "xfce" in actual else "cinnamon"


def accion_para(lugar, sistema=None):
    """El texto de lugares.ini para este sistema ('control.exe', 'teclas:win+d'...)."""
    sistema = sistema or escritorio()
    return lugar.acciones.get(sistema) or (lugar.acciones.get("linux") if sistema != "windows" else None) \
        or (lugar.acciones.get("cinnamon") if sistema != "windows" else None)


def elegir_programa(texto, existe=None):
    """De 'nemo computer:/// | nautilus' el primero que esté instalado: lista de argumentos, o None."""
    existe = existe or shutil.which  # se busca al usar (así se puede cambiar en pruebas)
    for opcion in texto.split("|"):
        partes = shlex.split(opcion.strip(), posix=not EN_WINDOWS)
        if partes and existe(partes[0]):
            return partes
    return None


@dataclass
class Plan:
    """Qué hay que hacer para abrir el lugar."""
    tipo: str          # programa, uri, shell, carpeta, teclas, ninguno, falta
    dato: object = None
    nota: str = ""


def planear(lugar, idioma="es", sistema=None, existe=None):
    existe = existe or shutil.which  # se busca al usar (así se puede cambiar en pruebas)
    sistema = sistema or escritorio()
    accion = accion_para(lugar, sistema)
    nota = lugar.nota(sistema, idioma) if sistema != "windows" else ""
    if not accion or accion.lower() == "ninguno":
        return Plan("ninguno", nota=nota)
    for prefijo in ("uri:", "shell:", "carpeta:", "teclas:"):
        if accion.lower().startswith(prefijo):
            dato = accion[len(prefijo):].strip()
            tipo = prefijo[:-1]
            if tipo == "teclas" and sistema != "windows" and not existe("xdotool"):
                return Plan("falta", "xdotool", nota)
            return Plan(tipo, dato, nota)
    if sistema == "windows":
        return Plan("programa", shlex.split(accion, posix=False), nota)
    programa = elegir_programa(accion, existe)
    if programa is None:
        return Plan("falta", " o ".join(o.strip().split()[0] for o in accion.split("|") if o.strip()), nota)
    return Plan("programa", programa, nota)


# ================================================================ abrir de verdad

VK = {"win": 0x5B, "ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10,
      **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz"}}


def apretar_teclas(combinacion):
    """'win+d' en Windows (SendInput), 'super+d' en Linux (xdotool). Espera antes que se
    suelten las teclas de Kuruf (Control derecho), para no mezclarlas."""
    from .actuar import esperar_teclas_sueltas

    esperar_teclas_sueltas()
    teclas = [t.strip().lower() for t in combinacion.split("+") if t.strip()]
    if not EN_WINDOWS:
        nombres = {"super": "super", "win": "super", "ctrl": "ctrl", "alt": "alt", "shift": "shift"}
        subprocess.Popen(["xdotool", "key", "+".join(nombres.get(t, t) for t in teclas)])
        return
    import ctypes

    codigos = [VK[t] for t in teclas]
    for vk in codigos:
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    for vk in reversed(codigos):
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)


def abrir(plan):
    """Hace lo planeado (menos 'carpeta', que la atiende la orden abrir de siempre)."""
    if plan.tipo == "teclas":
        apretar_teclas(plan.dato)
    elif plan.tipo == "uri":
        if EN_WINDOWS:
            os.startfile(plan.dato)
        else:
            subprocess.Popen(["xdg-open", plan.dato], start_new_session=True)
    elif plan.tipo == "shell":
        subprocess.Popen(["explorer.exe", f"shell:{plan.dato}"])
    elif plan.tipo == "programa":
        opciones = {"start_new_session": True} if not EN_WINDOWS else {}
        if EN_WINDOWS and len(plan.dato) == 1:
            os.startfile(plan.dato[0])  # como doble clic: con los permisos normales de la persona
        else:
            subprocess.Popen(plan.dato, **opciones)
    else:
        raise ValueError(plan.tipo)
