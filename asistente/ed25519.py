# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Firma digital Ed25519 en Python puro, sin librerías extra.

Escrita a partir de la descripción matemática del RFC 8032 (sección 5.1).
Sirve para revisar los códigos de agradecimiento sin internet: el programa
solo lleva la clave pública. Firmar (con la clave privada) lo hace solo la
herramienta aparte de Punky (herramientas/codigos_agradecimiento.py).

Es lenta comparada con una librería en C, pero revisar un código tarda
milisegundos, que es todo lo que se necesita.
"""

import hashlib

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)  # raíz cuadrada de -1


def _sha512(datos):
    return hashlib.sha512(datos).digest()


def _inv(x):
    return pow(x, P - 2, P)


# Puntos en coordenadas extendidas (X, Y, Z, T), con x = X/Z, y = Y/Z, x*y = T/Z.

def _sumar(a, b):
    x1, y1, z1, t1 = a
    x2, y2, z2, t2 = b
    A = (y1 - x1) * (y2 - x2) % P
    B = (y1 + x1) * (y2 + x2) % P
    C = 2 * t1 * t2 * D % P
    Dd = 2 * z1 * z2 % P
    E, F, G, H = B - A, Dd - C, Dd + C, B + A
    return (E * F % P, G * H % P, F * G % P, E * H % P)


def _multiplicar(n, punto):
    resultado = (0, 1, 1, 0)  # punto neutro
    while n > 0:
        if n & 1:
            resultado = _sumar(resultado, punto)
        punto = _sumar(punto, punto)
        n >>= 1
    return resultado


def _iguales(a, b):
    x1, y1, z1, _ = a
    x2, y2, z2, _ = b
    return (x1 * z2 - x2 * z1) % P == 0 and (y1 * z2 - y2 * z1) % P == 0


def _recuperar_x(y, signo):
    if y >= P:
        return None
    x2 = (y * y - 1) * _inv(D * y * y + 1) % P
    if x2 == 0:
        return None if signo else 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P != 0:
        x = x * I % P
    if (x * x - x2) % P != 0:
        return None
    if (x & 1) != signo:
        x = P - x
    return x


_GY = 4 * _inv(5) % P
_GX = _recuperar_x(_GY, 0)
G = (_GX, _GY, 1, _GX * _GY % P)


def _comprimir(punto):
    x, y, z, _ = punto
    zi = _inv(z)
    x, y = x * zi % P, y * zi % P
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _descomprimir(datos):
    if len(datos) != 32:
        return None
    y = int.from_bytes(datos, "little")
    signo = y >> 255
    y &= (1 << 255) - 1
    x = _recuperar_x(y, signo)
    if x is None:
        return None
    return (x, y, 1, x * y % P)


def _expandir(privada):
    if len(privada) != 32:
        raise ValueError("La clave privada debe tener 32 bytes")
    h = _sha512(privada)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def clave_publica(privada):
    """Clave pública (32 bytes) de una clave privada (32 bytes)."""
    a, _ = _expandir(privada)
    return _comprimir(_multiplicar(a, G))


def firmar(privada, mensaje):
    """Firma de 64 bytes."""
    a, prefijo = _expandir(privada)
    A = _comprimir(_multiplicar(a, G))
    r = int.from_bytes(_sha512(prefijo + mensaje), "little") % L
    R = _comprimir(_multiplicar(r, G))
    h = int.from_bytes(_sha512(R + A + mensaje), "little") % L
    s = (r + h * a) % L
    return R + int.to_bytes(s, 32, "little")


def verificar(publica, mensaje, firma):
    """True si la firma es válida para ese mensaje y esa clave pública."""
    if len(publica) != 32 or len(firma) != 64:
        return False
    A = _descomprimir(publica)
    R = _descomprimir(firma[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(firma[32:], "little")
    if s >= L:
        return False
    h = int.from_bytes(_sha512(firma[:32] + publica + mensaje), "little") % L
    return _iguales(_multiplicar(s, G), _sumar(R, _multiplicar(h, A)))
