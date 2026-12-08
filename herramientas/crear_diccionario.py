# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arma la lista de palabras del autocorrector (0.2.8) desde un diccionario Hunspell.

Fuente: diccionario español de Chile (es_CL) del proyecto RLA-ES, el mismo de
LibreOffice (https://github.com/LibreOffice/dictionaries/tree/master/es),
con triple licencia GPL 3+, LGPL 3+ o MPL 1.1+ (ver licencias/diccionario-es-LICENSE.md).

Expande los afijos (SFX y PFX, con sus clases de continuación) y guarda una
palabra por línea, ordenadas, en diccionarios/palabras_es.txt.gz, y sus huellas
numéricas ordenadas en diccionarios/palabras_es.huellas.npy (lo único que usa Kuruf).

Uso, desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe herramientas\\crear_diccionario.py
"""

import gzip
import re
import sys
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
FUENTES = PROYECTO / "herramientas" / "fuentes-diccionario"
SALIDA = PROYECTO / "diccionarios" / "palabras_es.txt.gz"
HUELLAS = PROYECTO / "diccionarios" / "palabras_es.huellas.npy"


def huella(palabra):
    """Número de 64 bits de una palabra (crc32 y adler32 de su UTF-8). Lo mismo usa
    asistente/autocorrector.py: así basta con las huellas para saber si una palabra existe."""
    import zlib

    datos = palabra.encode("utf-8")
    return (zlib.crc32(datos) << 32) | zlib.adler32(datos)


def leer_afijos(archivo):
    reglas = {}  # bandera -> (tipo, cruza, [(quitar, agregar, banderas, condición)])
    lineas = archivo.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lineas):
        partes = lineas[i].split()
        if len(partes) == 4 and partes[0] in ("SFX", "PFX") and partes[3].isdigit():
            tipo, bandera, cruza, n = partes[0], partes[1], partes[2] == "Y", int(partes[3])
            lista = []
            for linea in lineas[i + 1:i + 1 + n]:
                p = linea.split()
                quitar = "" if p[2] == "0" else p[2]
                agregar, _, banderas = p[3].partition("/")
                agregar = "" if agregar == "0" else agregar
                condicion = p[4] if len(p) > 4 else "."
                patron = re.compile((condicion + "$") if tipo == "SFX" else ("^" + condicion))
                lista.append((quitar, agregar, banderas, patron))
            reglas.setdefault(bandera, (tipo, cruza, []))[2].extend(lista)
            i += n + 1
            continue
        i += 1
    return reglas


def aplicar(palabra, bandera, reglas):
    """Formas de 'palabra' con la regla 'bandera': [(forma, banderas de continuación)]."""
    tipo, _, lista = reglas.get(bandera, (None, False, []))
    formas = []
    for quitar, agregar, banderas, patron in lista:
        if not patron.search(palabra):
            continue
        if tipo == "SFX":
            if quitar and not palabra.endswith(quitar):
                continue
            base = palabra[:len(palabra) - len(quitar)] if quitar else palabra
            formas.append((base + agregar, banderas))
        else:
            if quitar and not palabra.startswith(quitar):
                continue
            formas.append((agregar + palabra[len(quitar):], banderas))
    return formas


def expandir(palabra, banderas, reglas):
    resultado = {palabra}
    sufijos = []
    for b in banderas:
        tipo, cruza, _ = reglas.get(b, (None, False, []))
        if tipo == "SFX":
            for forma, cont in aplicar(palabra, b, reglas):
                resultado.add(forma)
                sufijos.append((forma, cruza))
                for c in cont:  # clase de continuación (por ejemplo, el plural)
                    for forma2, _ in aplicar(forma, c, reglas):
                        resultado.add(forma2)
    for b in banderas:
        tipo, cruza, _ = reglas.get(b, (None, False, []))
        if tipo == "PFX":
            for forma, _ in aplicar(palabra, b, reglas):
                resultado.add(forma)
            if cruza:
                for forma_s, cruza_s in sufijos:
                    if cruza_s:
                        for forma, _ in aplicar(forma_s, b, reglas):
                            resultado.add(forma)
    return resultado


def main():
    reglas = leer_afijos(FUENTES / "es_CL.aff")
    lineas = (FUENTES / "es_CL.dic").read_text(encoding="utf-8").splitlines()[1:]
    palabras = set()
    for linea in lineas:
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        palabra, _, banderas = linea.partition("/")
        banderas = banderas.split()[0] if banderas else ""
        palabras |= expandir(palabra, banderas, reglas)
    palabras = sorted(p for p in palabras if p and " " not in p)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(SALIDA, "wt", encoding="utf-8", compresslevel=9) as f:
        f.write("\n".join(palabras) + "\n")
    print(f"{len(palabras)} palabras en {SALIDA} ({SALIDA.stat().st_size // 1024} KB)")
    import numpy as np

    huellas = np.unique(np.array([huella(p) for p in palabras], dtype=np.uint64))
    np.save(HUELLAS, huellas)
    print(f"{len(huellas)} huellas en {HUELLAS} ({HUELLAS.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    sys.exit(main())
