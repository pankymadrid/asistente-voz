# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Diccionario: "qué significa zapallo", "define zapallo".

Fuente libre: Wikcionario en español (es.wiktionary.org), con licencia
CC BY-SA. Al leer una definición se nombra la fuente. No se usa el
diccionario de la RAE porque tiene derechos de autor.

Dos formas (se eligen al instalar):
  - Liviana (recomendada): busca en internet, en la API de Wikcionario.
    Solo se envía la palabra buscada, sin datos de la persona.
  - Completa: un diccionario local (diccionario.sqlite), sin internet. Se arma
    con herramientas/crear_diccionario.py a partir del volcado público de
    Wikcionario. Si existe, se usa primero.
"""

import json
import logging
import re
import urllib.parse

from . import VERSION
from .configuracion import PROYECTO, carpeta_datos

log = logging.getLogger(__name__)

API = "https://es.wiktionary.org/w/api.php"
AGENTE = f"Kuruf/{VERSION} (asistente de voz accesible, software libre)"
MAX_DEFINICIONES = 3
CREDITO = "Fuente: Wikcionario."


def archivos_locales():
    """Lugares donde puede estar el diccionario completo."""
    return [carpeta_datos() / "diccionario" / "diccionario.sqlite",
            PROYECTO / "diccionario" / "diccionario.sqlite"]


def diccionario_local():
    for ruta in archivos_locales():
        if ruta.exists():
            return ruta
    return None


class SinConexion(Exception):
    pass


# ------------------------------------------------------------------ limpiar el texto de Wikcionario

def _plantilla(m):
    """{{plm|calabaza}} -> calabaza; {{csem|botánica}} -> (nada); {{l|es|casa}} -> casa."""
    partes = [p for p in m.group(1).split("|") if "=" not in p]
    nombre = partes[0].strip().lower() if partes else ""
    if nombre in ("plm", "l+", "l", "plmp") and len(partes) > 1:
        return partes[-1]
    if nombre in ("taxón", "taxon") and len(partes) > 1:
        return partes[1]
    if nombre in ("impropia",) and len(partes) > 1:
        return partes[1]
    return ""


def limpiar_wikitexto(texto):
    texto = re.sub(r"<ref[^>]*/>", "", texto)
    texto = re.sub(r"<ref[^>]*>.*?</ref>", "", texto, flags=re.S)
    texto = re.sub(r"<[^>]+>", "", texto)
    for _ in range(3):  # plantillas anidadas
        texto = re.sub(r"\{\{([^{}]*)\}\}", _plantilla, texto)
    texto = re.sub(r"\[\[(?:Archivo|File|Imagen|Image):[^\]]*\]\]", "", texto)
    texto = re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"\2", texto)
    texto = re.sub(r"\[\[([^\]]*)\]\]", r"\1", texto)
    texto = texto.replace("'''", "").replace("''", "")
    texto = re.sub(r"\s+", " ", texto).strip(" :;")
    return texto


def definiciones_de_wikitexto(wikitexto):
    """Las definiciones en español de una página de Wikcionario (lista de textos)."""
    # Solo la sección en español: desde "{{lengua|es}}" hasta la próxima lengua.
    m = re.search(r"^==\s*\{\{lengua\|es\}\}\s*==", wikitexto, flags=re.M)
    if not m:
        return []
    seccion = wikitexto[m.end():]
    otra = re.search(r"^==\s*\{\{lengua\|", seccion, flags=re.M)
    if otra:
        seccion = seccion[:otra.start()]
    definiciones = []
    for linea in seccion.splitlines():
        d = re.match(r"^;\s*\d+[^:]*:(.*)$", linea)
        if d:
            limpio = limpiar_wikitexto(d.group(1))
            limpio = limpio[:1].upper() + limpio[1:]
            if limpio and limpio not in definiciones:
                definiciones.append(limpio)
    return definiciones


# ------------------------------------------------------------------ buscar

def _buscar_local(palabra):
    import sqlite3  # 0.2.6: se carga solo al usarlo, para iniciar más rápido

    ruta = diccionario_local()
    if ruta is None:
        return None
    try:
        with sqlite3.connect(f"file:{ruta}?mode=ro", uri=True) as con:
            fila = con.execute("SELECT definiciones FROM palabras WHERE palabra = ?", (palabra,)).fetchone()
        return json.loads(fila[0]) if fila else []
    except (sqlite3.Error, ValueError):
        log.exception("No se pudo leer el diccionario local")
        return None


def _buscar_internet(palabra, tiempo=10):
    import urllib.request  # 0.2.6: se carga solo al usarlo

    from . import red

    parametros = urllib.parse.urlencode({"action": "parse", "page": palabra, "prop": "wikitext",
                                         "format": "json", "formatversion": "2", "redirects": "1"})
    pedido = urllib.request.Request(f"{API}?{parametros}", headers={"User-Agent": AGENTE})
    try:
        with red.abrir(pedido, tiempo) as r:  # 0.2.9: certificado seguro
            datos = json.loads(r.read().decode("utf-8"))
    except OSError as e:
        raise SinConexion() from e
    if "error" in datos:
        return []
    return definiciones_de_wikitexto(datos.get("parse", {}).get("wikitext", ""))


def buscar(palabra):
    """Definiciones de la palabra (lista, puede estar vacía).

    Lanza SinConexion si hay que buscar en internet y no se pudo.
    """
    palabra = palabra.strip().strip("¿?¡!.,;:\"'").strip()
    if not palabra:
        return []
    for forma in dict.fromkeys([palabra.lower(), palabra]):
        local = _buscar_local(forma)
        if local:
            return local
    if diccionario_local() is not None:
        # Hay diccionario completo pero no la tiene: igual se prueba en internet si se puede.
        try:
            return _buscar_internet(palabra.lower())
        except SinConexion:
            return []
    resultado = _buscar_internet(palabra.lower())
    if not resultado and palabra.lower() != palabra:
        resultado = _buscar_internet(palabra)
    return resultado


def responder(palabra):
    """Frase para decir con las definiciones (lanza SinConexion)."""
    definiciones = buscar(palabra)
    if not definiciones:
        return f"No encontré {palabra} en el diccionario."
    partes = definiciones[:MAX_DEFINICIONES]
    if len(partes) == 1:
        texto = f"{palabra}: {partes[0].rstrip('.')}."
    else:
        texto = f"{palabra} tiene {len(definiciones)} significados. " + " ".join(
            f"{i}: {d.rstrip('.')}." for i, d in enumerate(partes, 1))
    return f"{texto} {CREDITO}"


def limpiar_palabra(texto):
    """'la palabra zapallo' -> 'zapallo'."""
    t = texto.strip().strip("¿?¡!.,;:").strip()
    t = re.sub(r"^(?:la palabra|el termino|la expresion|la expresión|el|la|los|las|un|una) ", "", t, flags=re.I)
    return t.strip()

