# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Los íconos que crea este programa son CC0 1.0 (dominio público): ver iconos/LICENCIA.txt.
# El programa mismo: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Crea el ícono de Kuruf: una letra K mayúscula, gruesa, sobre fondo transparente.

Uso, desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe herramientas\\crear_iconos.py

La K se dibuja con tres figuras geométricas (el palo y los dos brazos), sin usar
ninguna fuente tipográfica, así que no depende de la licencia de una fuente.
Solo usa numpy (ya está en el proyecto) y la biblioteca estándar de Python: los
PNG y los .ico se escriben a mano (zlib y struct).

Deja en la carpeta iconos:
  kuruf-negra.png      K negra sobre transparente, 256 px (para fondos claros).
  kuruf-blanca.png     K blanca sobre transparente, 256 px (fondos oscuros y alto contraste).
  kuruf-NN.png         0.2.8: K blanca gruesa sobre un cuadrado morado oscuro con borde claro,
                       en 16, 20, 24, 32, 48, 64, 128 y 256 px (Linux: ícono de la aplicación).
  kuruf.ico            0.2.8: el mismo diseño, todos los tamaños: .exe, instalador y accesos directos.
  kuruf-borde.ico      El diseño anterior (K negra con borde blanco), por si se quiere volver a él.
  kuruf-negra.ico      K negra sin borde (bandeja con tema claro).
  kuruf-blanca.ico     K blanca sin borde (bandeja con tema oscuro o alto contraste).
"""

import struct
import zlib
from pathlib import Path

import numpy as np

PROYECTO = Path(__file__).resolve().parent.parent
ICONOS = PROYECTO / "iconos"
TAMANOS = (16, 20, 24, 32, 48, 64, 128, 256)

# La K en un cuadrado de 0 a 1 (y hacia abajo). Cada figura es convexa.
PALO = [(0.17, 0.08), (0.40, 0.08), (0.40, 0.92), (0.17, 0.92)]
BRAZO_ARRIBA = [(0.57, 0.08), (0.85, 0.08), (0.40, 0.80), (0.40, 0.352)]
BRAZO_ABAJO = [(0.42, 0.55), (0.637, 0.42), (0.88, 0.92), (0.60, 0.92)]
FIGURAS = (PALO, BRAZO_ARRIBA, BRAZO_ABAJO)

NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
MORADO = (26, 8, 48)        # 0.2.8: el mismo fondo de las ventanas de Kuruf
BORDE_CLARO = (215, 200, 255)


def placa(tamano, muestras=8):
    """0.2.8: K blanca gruesa sobre un cuadrado redondeado morado oscuro con borde claro.
    Contraste de la K blanca sobre el morado: más de 17 a 1."""
    paso = 1.0 / (tamano * muestras)
    c = (np.arange(tamano * muestras) + 0.5) * paso
    px, py = np.meshgrid(c, c)
    radio = 0.18

    def cuadrado(margen):
        # Distancia a un cuadrado redondeado (negativa dentro).
        qx = np.abs(px - 0.5) - (0.5 - margen - radio)
        qy = np.abs(py - 0.5) - (0.5 - margen - radio)
        fuera = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radio
        return fuera <= 0

    def promedio(m):
        return m.reshape(tamano, muestras, tamano, muestras).mean(axis=(1, 3))

    grosor_borde = max(1.0 / tamano, 0.045)
    exterior = promedio(cuadrado(0.0))
    interior = promedio(cuadrado(grosor_borde))
    # La K un poco más chica (cabe dentro del borde) y más gruesa.
    escala, centro = 0.74, 0.5
    kx, ky = (px - centro) / escala + centro, (py - centro) / escala + centro
    dentro = np.zeros(px.shape, dtype=bool)
    engrosar = max(0.6 / tamano, 0.025)
    for figura in FIGURAS:
        dentro |= _dentro(kx, ky, figura, engrosar)
    k = promedio(dentro) * interior
    rgba = np.zeros((tamano, tamano, 4))
    for i in range(3):
        rgba[..., i] = (BORDE_CLARO[i] * (exterior - interior) + MORADO[i] * (interior - k)
                        + BLANCO[i] * k) / np.maximum(exterior, 1e-9)
    rgba[..., 3] = exterior * 255
    return np.clip(np.rint(rgba), 0, 255).astype(np.uint8)


def _dentro(px, py, figura, crecer=0.0):
    """True donde el punto está dentro de la figura convexa (agrandada en 'crecer')."""
    pts = figura
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))
    signo = 1.0 if area > 0 else -1.0
    resultado = np.ones(px.shape, dtype=bool)
    for i in range(len(pts)):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % len(pts)]
        ex, ey = bx - ax, by - ay
        largo = (ex * ex + ey * ey) ** 0.5
        nx, ny = ey / largo * signo, -ex / largo * signo  # normal hacia afuera
        distancia = (px - ax) * nx + (py - ay) * ny
        resultado &= distancia <= crecer
    return resultado


def cobertura(tamano, crecer_px=0.0, muestras=8):
    """Fracción de cada píxel cubierta por la K (suavizado con muestras x muestras puntos)."""
    paso = 1.0 / (tamano * muestras)
    coords = (np.arange(tamano * muestras) + 0.5) * paso
    px, py = np.meshgrid(coords, coords)
    dentro = np.zeros(px.shape, dtype=bool)
    for figura in FIGURAS:
        dentro |= _dentro(px, py, figura, crecer_px / tamano)
    return dentro.reshape(tamano, muestras, tamano, muestras).mean(axis=(1, 3))


def imagen(tamano, color, borde=None):
    """Arreglo RGBA (tamano x tamano x 4) con la K del color pedido y, si se pide, un borde."""
    k = cobertura(tamano)
    rgba = np.zeros((tamano, tamano, 4), dtype=np.float64)
    if borde is not None:
        grosor = max(1.0, round(tamano * 0.035))
        fuera = cobertura(tamano, grosor)
        rgba[..., :3] = borde
        rgba[..., 3] = fuera
    # La K encima del borde ("over").
    alfa_abajo = rgba[..., 3]
    alfa = k + alfa_abajo * (1 - k)
    for c in range(3):
        mezcla = color[c] * k + rgba[..., c] * alfa_abajo * (1 - k)
        rgba[..., c] = np.divide(mezcla, alfa, out=np.zeros_like(mezcla), where=alfa > 0)
    rgba[..., 3] = alfa * 255
    return np.clip(np.rint(rgba), 0, 255).astype(np.uint8)


def png(rgba):
    """Bytes de un PNG RGBA de 8 bits."""
    alto, ancho = rgba.shape[:2]
    crudo = b"".join(b"\x00" + rgba[y].tobytes() for y in range(alto))

    def trozo(tipo, datos):
        return (struct.pack(">I", len(datos)) + tipo + datos
                + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 6, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(crudo, 9))
            + trozo(b"IEND", b""))


def bmp_ico(rgba):
    """Imagen para un .ico en formato BMP de 32 bits (con su máscara), como usa Windows."""
    alto, ancho = rgba.shape[:2]
    cabecera = struct.pack("<IiiHHIIiiII", 40, ancho, alto * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    bgra = rgba[::-1, :, [2, 1, 0, 3]]  # de abajo hacia arriba, en orden azul-verde-rojo-alfa
    fila_mascara = ((ancho + 31) // 32) * 4
    mascara = bytearray()
    for y in range(alto - 1, -1, -1):
        bits = np.packbits(rgba[y, :, 3] == 0).tobytes()
        mascara += bits + b"\x00" * (fila_mascara - len(bits))
    return cabecera + bgra.tobytes() + bytes(mascara)


def ico(imagenes):
    """Bytes de un .ico con varias imágenes: {tamaño: rgba}. El de 256 va en PNG."""
    entradas, datos = [], []
    desplazamiento = 6 + 16 * len(imagenes)
    for tamano in sorted(imagenes):
        contenido = png(imagenes[tamano]) if tamano >= 256 else bmp_ico(imagenes[tamano])
        lado = 0 if tamano >= 256 else tamano
        entradas.append(struct.pack("<BBBBHHII", lado, lado, 0, 0, 1, 32, len(contenido), desplazamiento))
        datos.append(contenido)
        desplazamiento += len(contenido)
    return struct.pack("<HHH", 0, 1, len(imagenes)) + b"".join(entradas) + b"".join(datos)


def crear(carpeta=ICONOS):
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "kuruf-negra.png").write_bytes(png(imagen(256, NEGRO)))
    (carpeta / "kuruf-blanca.png").write_bytes(png(imagen(256, BLANCO)))
    con_borde = {t: imagen(t, NEGRO, BLANCO) for t in TAMANOS}
    (carpeta / "kuruf-borde.ico").write_bytes(ico(con_borde))
    placas = {t: placa(t) for t in TAMANOS}  # 0.2.8: diseño para baja visión
    for t, rgba in placas.items():
        (carpeta / f"kuruf-{t}.png").write_bytes(png(rgba))
    (carpeta / "kuruf.ico").write_bytes(ico(placas))
    bandeja = (16, 20, 24, 32, 48, 64)
    (carpeta / "kuruf-negra.ico").write_bytes(ico({t: imagen(t, NEGRO) for t in bandeja}))
    (carpeta / "kuruf-blanca.ico").write_bytes(ico({t: imagen(t, BLANCO) for t in bandeja}))
    return carpeta


if __name__ == "__main__":
    print(f"Íconos listos en {crear()}")
