# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Herramienta solo para Punky (0.2.8): sumas y firma de los archivos de cada Release.

Uso (desde la carpeta del proyecto):
    .venv\\Scripts\\python.exe herramientas\\firmar_release.py nueva-clave
        Solo la primera vez: crea la clave de las actualizaciones (distinta de la de
        los códigos de agradecimiento) y muestra la clave pública para el programa.
    .venv\\Scripts\\python.exe herramientas\\firmar_release.py firmar CARPETA
        Escribe CARPETA\\SHA256SUMS.txt (la suma SHA-256 de cada archivo, como sha256sum)
        y CARPETA\\SHA256SUMS.txt.sig (la firma Ed25519 de ese archivo, en hexadecimal).
        Los dos se suben a la Release junto con los paquetes.

La clave privada queda en claves-privadas\\clave-actualizaciones-ed25519.txt (carpeta
en .gitignore, el instalador no la incluye). Guarda una copia de respaldo aparte.
"""

import hashlib
import os
import sys
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROYECTO))

from asistente import ed25519  # noqa: E402

ARCHIVO_CLAVE = PROYECTO / "claves-privadas" / "clave-actualizaciones-ed25519.txt"
SUMAS = "SHA256SUMS.txt"


def suma(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def nueva_clave():
    if ARCHIVO_CLAVE.exists():
        sys.exit(f"Ya existe {ARCHIVO_CLAVE}; no la piso.")
    privada = os.urandom(32)
    ARCHIVO_CLAVE.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO_CLAVE.write_text(privada.hex() + "\n", encoding="ascii")
    print("Clave pública (va en asistente/actualizaciones.py, CLAVE_PUBLICA):")
    print(ed25519.clave_publica(privada).hex())


def firmar(carpeta):
    carpeta = Path(carpeta)
    privada = bytes.fromhex(ARCHIVO_CLAVE.read_text(encoding="ascii").split()[0])
    lineas = []
    for ruta in sorted(carpeta.iterdir()):
        if ruta.is_file() and ruta.name not in (SUMAS, SUMAS + ".sig") and ruta.suffix != ".md":
            lineas.append(f"{suma(ruta)}  {ruta.name}")
    texto = "\n".join(lineas) + "\n"
    (carpeta / SUMAS).write_text(texto, encoding="utf-8", newline="\n")
    firma = ed25519.firmar(privada, texto.encode("utf-8"))
    (carpeta / (SUMAS + ".sig")).write_text(firma.hex() + "\n", encoding="ascii")
    print(texto)
    print(f"Firmado: {carpeta / (SUMAS + '.sig')}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "nueva-clave":
        nueva_clave()
    elif len(sys.argv) >= 3 and sys.argv[1] == "firmar":
        firmar(sys.argv[2])
    else:
        print(__doc__)
