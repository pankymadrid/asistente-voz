# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Textos en español e inglés (nuevo en 0.2.4).

Los textos de las ventanas y las frases principales están en textos_es.ini y
textos_en.ini, en la carpeta del programa. Se pueden corregir con el Bloc de
notas: cada línea es "clave = texto". Lo que va entre llaves, como {tecla}, lo
completa el programa (no traducirlo). Si a un idioma le falta un texto, se usa
el del español.
"""

import configparser
import logging
import sys

from . import configuracion as cfg

log = logging.getLogger(__name__)

IDIOMAS = cfg.IDIOMAS
_idioma = "es"
_tablas = {}  # idioma -> (marca de tiempo del archivo, {clave: texto})


def usar(idioma):
    """Elige el idioma de los textos ("es" o "en")."""
    global _idioma
    _idioma = idioma if idioma in IDIOMAS else "es"


def actual():
    return _idioma


def archivo(idioma):
    return cfg.PROYECTO / f"textos_{idioma}.ini"


def _tabla(idioma):
    ruta = archivo(idioma)
    try:
        marca = ruta.stat().st_mtime
    except OSError:
        return {}
    guardada = _tablas.get(idioma)
    if guardada and guardada[0] == marca:
        return guardada[1]
    cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cp.optionxform = str
    try:
        cp.read(ruta, encoding="utf-8-sig")  # -sig: también si el Bloc de notas puso BOM
    except configparser.Error:
        log.exception("%s tiene un error", ruta.name)
        return guardada[1] if guardada else {}
    tabla = {}
    for seccion in cp.sections():
        for clave, texto in cp.items(seccion):
            tabla[clave] = texto.strip().replace("\\n", "\n")
    _tablas[idioma] = (marca, tabla)
    return tabla


EN_LINUX = sys.platform != "win32"


def t(clave, defecto=None, **datos):
    """El texto de 'clave' en el idioma elegido (si falta, en español).

    0.2.11: en Linux se usa primero 'clave.linux' si existe (Orca en vez de NVDA, Linux en
    vez de Windows); si no, el texto de siempre."""
    texto = None
    if EN_LINUX:
        texto = _tabla(_idioma).get(clave + ".linux")
        if texto is None and _idioma != "es" and _tabla(_idioma).get(clave) is None:
            texto = _tabla("es").get(clave + ".linux")
    if texto is None:
        texto = _tabla(_idioma).get(clave)
    if texto is None and defecto is None and _idioma != "es":
        texto = _tabla("es").get(clave)
    if texto is None:
        texto = defecto if defecto is not None else clave
    if datos:
        try:
            texto = texto.format(**datos)
        except (KeyError, IndexError, ValueError):
            log.warning("Texto %s con datos que no calzan: %r", clave, texto)
    return texto


def opciones(nombre, diccionario):
    """Opciones de una lista desplegable traducidas: claves 'opcion.<nombre>.<valor>'."""
    return {valor: t(f"opcion.{nombre}.{valor}", texto) for valor, texto in diccionario.items()}


def tecla(nombre):
    """Nombre de la tecla del asistente para decirlo: 'Control derecho' o 'Right Control'."""
    return t(f"opcion.teclas.{nombre}", cfg.TECLAS.get(nombre, nombre))
