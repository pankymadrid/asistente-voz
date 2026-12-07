# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Diccionario sin internet (instalación completa). PREPARADO, todavía sin usar de verdad.

Arma diccionario.sqlite a partir del volcado público de Wikcionario en español
(eswiktionary-latest-pages-articles.xml.bz2, de dumps.wikimedia.org):
  1. Descarga el volcado (del orden de 100 MB; el tamaño cambia con el tiempo).
  2. Lee cada página, saca las definiciones en español (diccionario.py) y las
     guarda en una base de datos SQLite (búsqueda rápida, sin inteligencia artificial).
  3. Borra el volcado descargado. El diccionario queda en la carpeta de datos
     del usuario: %APPDATA%\\Kuruf\\diccionario\\diccionario.sqlite.

El texto de Wikcionario tiene licencia CC BY-SA: el asistente nombra la fuente
al leer cada definición.

También se puede usar a mano, con un volcado ya descargado:
    python -m asistente.diccionario_local ARCHIVO.xml.bz2 [SALIDA.sqlite]
"""

import bz2
import json
import logging
import os
import sqlite3
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .configuracion import carpeta_datos
from .diccionario import AGENTE, definiciones_de_wikitexto

log = logging.getLogger(__name__)

VOLCADO = "https://dumps.wikimedia.org/eswiktionary/latest/eswiktionary-latest-pages-articles.xml.bz2"
TEXTO_PREGUNTA = ("Para el diccionario sin internet, voy a descargar el volcado público de Wikcionario "
                  "(del orden de 100 megabytes) y a armar el diccionario en este equipo (entre 30 y 100 "
                  "megabytes). Puede tardar bastante. ¿Lo hago ahora?")


def destino():
    return carpeta_datos() / "diccionario" / "diccionario.sqlite"


def construir(origen, salida, al_avanzar=None):
    """Lee un volcado (.xml o .xml.bz2) y crea la base de datos. Devuelve cuántas palabras guardó."""
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = salida.with_suffix(".tmp")
    if temporal.exists():
        temporal.unlink()
    abrir = bz2.open if str(origen).endswith(".bz2") else open
    con = sqlite3.connect(temporal)
    cuantas = 0
    try:
        con.execute("CREATE TABLE palabras (palabra TEXT PRIMARY KEY, definiciones TEXT NOT NULL)")
        with abrir(origen, "rb") as archivo:
            titulo, espacio = None, None
            for _, elemento in ET.iterparse(archivo, events=("end",)):
                etiqueta = elemento.tag.rsplit("}", 1)[-1]
                if etiqueta == "title":
                    titulo = elemento.text
                elif etiqueta == "ns":
                    espacio = elemento.text
                elif etiqueta == "text" and espacio == "0" and titulo:
                    definiciones = definiciones_de_wikitexto(elemento.text or "")
                    if definiciones:
                        con.execute("INSERT OR REPLACE INTO palabras VALUES (?, ?)",
                                    (titulo, json.dumps(definiciones, ensure_ascii=False)))
                        cuantas += 1
                        if al_avanzar and cuantas % 20000 == 0:
                            al_avanzar(cuantas)
                elif etiqueta == "page":
                    titulo, espacio = None, None
                    elemento.clear()
        con.commit()
    finally:
        con.close()
    os.replace(temporal, salida)
    return cuantas


def descargar(ruta, al_avanzar=None):
    pedido = urllib.request.Request(VOLCADO, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(pedido, timeout=60) as r, open(ruta, "wb") as f:
        total = 0
        while True:
            bloque = r.read(1 << 20)
            if not bloque:
                break
            f.write(bloque)
            total += len(bloque)
            if al_avanzar and total % (20 << 20) < (1 << 20):
                al_avanzar(total)


def preparar(al_decir=lambda texto: None):
    """Descarga el volcado y arma el diccionario. Avisa por al_decir. Pensado para un hilo aparte."""
    carpeta = destino().parent
    carpeta.mkdir(parents=True, exist_ok=True)
    volcado = carpeta / "volcado.xml.bz2"
    try:
        al_decir("Descargando Wikcionario. Te aviso cuando termine.")
        descargar(volcado)
        al_decir("Descarga lista. Ahora armo el diccionario; esto también tarda.")
        n = construir(volcado, destino())
        al_decir(f"Diccionario sin internet listo, con {n} palabras.")
    except Exception:
        log.exception("No se pudo preparar el diccionario sin internet")
        al_decir("No pude preparar el diccionario sin internet. Quedó anotado en el registro.")
    finally:
        try:
            volcado.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    print(construir(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else destino()))
