# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Calculadora: sumar, restar, multiplicar y dividir, dicho con palabras.

"cuánto es 25 por 4", "cuánto es cien dividido en tres", "dos más dos por tres".
Respeta el orden de las operaciones (primero por y dividido, después más y menos).
Los resultados con decimales se redondean a dos.

No usa eval(): solo entiende números y las cuatro operaciones.
"""

import re

from .numeros import numero_a_texto, palabras_a_cifras

# Palabras de cada operación (texto ya normalizado: sin tildes ni signos).
OPERACIONES = [
    ("multiplicado por", "*"), ("dividido por", "/"), ("dividido entre", "/"),
    ("dividido en", "/"), ("dividido", "/"), ("partido por", "/"), ("partido en", "/"),
    ("entre", "/"), ("por", "*"), ("veces", "*"), ("x", "*"),
    ("mas", "+"), ("menos", "-"),
]
PALABRAS_PREGUNTA = ("cuanto es", "cuanto da", "cuanto son", "calcula", "calcular", "cuanto")


class DivisionPorCero(Exception):
    pass


def _fichas(texto):
    """Texto -> lista de números y operaciones, o None si no es una cuenta."""
    t = palabras_a_cifras(texto, articulos=True)
    for pregunta in PALABRAS_PREGUNTA:
        if t.startswith(pregunta + " "):
            t = t[len(pregunta) + 1:]
            break
    for palabras, signo in OPERACIONES:
        t = re.sub(rf"(?<![a-z]){palabras}(?![a-z])", f" {signo} ", t)
    fichas = []
    for parte in t.split():
        if parte in "+-*/":
            fichas.append(parte)
        else:
            try:
                fichas.append(float(parte))
            except ValueError:
                if parte in ("el", "la", "los", "las"):
                    continue
                return None
    # Debe ser: número, operación, número, operación, número...
    if len(fichas) < 3 or len(fichas) % 2 == 0:
        return None
    for i, f in enumerate(fichas):
        if (i % 2 == 0) != isinstance(f, float):
            return None
    return fichas


def calcular(texto):
    """Resultado (float) de la cuenta, o None si el texto no es una cuenta.

    Lanza DivisionPorCero si se divide por cero.
    """
    fichas = _fichas(texto)
    if fichas is None:
        return None
    # Primero multiplicar y dividir.
    pila = [fichas[0]]
    for i in range(1, len(fichas), 2):
        op, n = fichas[i], fichas[i + 1]
        if op == "*":
            pila[-1] *= n
        elif op == "/":
            if n == 0:
                raise DivisionPorCero()
            pila[-1] /= n
        else:
            pila += [op, n]
    resultado = pila[0]
    for i in range(1, len(pila), 2):
        resultado = resultado + pila[i + 1] if pila[i] == "+" else resultado - pila[i + 1]
    return resultado


def responder(texto):
    """Frase con el resultado, o None si no es una cuenta."""
    try:
        r = calcular(texto)
    except DivisionPorCero:
        return "No se puede dividir por cero."
    if r is None:
        return None
    redondeado = round(r, 2)
    if redondeado != r:
        return f"Da {numero_a_texto(redondeado)}, redondeado a dos decimales."
    return f"Da {numero_a_texto(redondeado)}."
