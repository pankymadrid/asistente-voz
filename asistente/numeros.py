# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Números dichos con palabras -> cifras, y cifras -> palabras para decirlas.

El reconocimiento de voz (Vosk) escribe los números con palabras:
"veinticinco por cuatro", "el veinte de diciembre". Aquí se pasan a cifras
para que la calculadora y las fechas los entiendan.
"""

import re

from .entender import normalizar

UNIDADES = {
    "cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17,
    "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiun": 21, "veintiuno": 21,
    "veintiuna": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
}
DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70,
           "ochenta": 80, "noventa": 90}
CENTENAS = {"cien": 100, "ciento": 100, "doscientos": 200, "doscientas": 200, "trescientos": 300,
            "trescientas": 300, "cuatrocientos": 400, "cuatrocientas": 400, "quinientos": 500,
            "quinientas": 500, "seiscientos": 600, "seiscientas": 600, "setecientos": 700,
            "setecientas": 700, "ochocientos": 800, "ochocientas": 800, "novecientos": 900,
            "novecientas": 900}
MULTIPLICADORES = {"mil": 1000, "millon": 1_000_000, "millones": 1_000_000}
PALABRAS_NUMERO = set(UNIDADES) | set(DECENAS) | set(CENTENAS) | set(MULTIPLICADORES)


def _valor_grupo(palabras):
    """Valor de una lista de palabras numéricas seguidas ("ciento veinte mil tres")."""
    total, actual = 0, 0
    for p in palabras:
        if p == "y":
            continue
        if p in UNIDADES:
            actual += UNIDADES[p]
        elif p in DECENAS:
            actual += DECENAS[p]
        elif p in CENTENAS:
            actual += CENTENAS[p]
        elif p == "mil":
            actual = max(actual, 1) * 1000
            total += actual
            actual = 0
        elif p in ("millon", "millones"):
            total = (total + max(actual, 1)) * 1_000_000
            actual = 0
        elif p.isdigit():
            actual += int(p)
    return total + actual


def palabras_a_cifras(texto, articulos=False):
    """'cuánto es veinticinco por cuatro' -> 'cuanto es 25 por 4' (texto normalizado).

    Con articulos=False, "un" y "una" solos se dejan como palabra ("una semana"
    sigue igual), salvo que vayan junto a otra palabra numérica.
    "coma" entre dos números hace decimales: "tres coma cinco" -> "3.5".
    """
    palabras = normalizar(texto).split()
    salida, grupo = [], []

    def cerrar():
        if not grupo:
            return
        if len(grupo) == 1 and grupo[0] in ("un", "una", "uno") and not articulos:
            salida.append(grupo[0])
        else:
            salida.append(str(_valor_grupo(grupo)))
        grupo.clear()

    for i, p in enumerate(palabras):
        if p in PALABRAS_NUMERO or (p.isdigit() and not grupo):
            if p.isdigit():
                cerrar()
                salida.append(p)
                continue
            grupo.append(p)
        elif p == "y" and grupo and i + 1 < len(palabras) and palabras[i + 1] in UNIDADES \
                and grupo[-1] in DECENAS:
            grupo.append(p)
        else:
            cerrar()
            salida.append(p)
    cerrar()
    texto = " ".join(salida)
    # "3 coma 5" -> "3.5"; "3 punto 5" también.
    texto = re.sub(r"(\d+) (?:coma|punto) (\d+)", r"\1.\2", texto)
    return texto


def numero_a_texto(n):
    """Número para decir en voz alta: 2.5 -> '2,5'; 3.0 -> '3'; con separador de miles."""
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if isinstance(n, int):
        return f"{n:,}".replace(",", ".") if abs(n) >= 10000 else str(n)
    texto = f"{n:,.2f}".rstrip("0").rstrip(".")
    entero, _, decimales = texto.partition(".")
    entero = entero.replace(",", ".") if abs(n) >= 10000 else entero.replace(",", "")
    return f"{entero},{decimales}" if decimales else entero
