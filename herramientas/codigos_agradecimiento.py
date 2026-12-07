# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Herramienta solo para Punky: crea códigos de agradecimiento firmados.

Uso (desde la carpeta del proyecto):
    .venv\\Scripts\\python.exe herramientas\\codigos_agradecimiento.py
        Pregunta el tipo y crea un código. Lo deja copiado en el portapapeles.
    ... codigos_agradecimiento.py codigo D      donación
    ... codigos_agradecimiento.py codigo P      pago
    ... codigos_agradecimiento.py codigo E      institución o empresa
    ... codigos_agradecimiento.py revisar CÓDIGO
    ... codigos_agradecimiento.py nueva-clave   solo la primera vez

La clave privada queda en claves-privadas\\clave-privada-ed25519.txt. Esa carpeta
está en .gitignore y el instalador no la incluye. Guarda una copia de respaldo
en un lugar seguro (por ejemplo un pendrive): si se pierde, los códigos nuevos
no servirán en los programas ya instalados. Si alguien la copia, podría crear
códigos falsos; en ese caso hay que crear otra clave y publicar una versión nueva.
"""

import os
import subprocess
import sys
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROYECTO))

from asistente import donaciones, ed25519  # noqa: E402

CARPETA_CLAVES = PROYECTO / "claves-privadas"
ARCHIVO_CLAVE = CARPETA_CLAVES / "clave-privada-ed25519.txt"


def leer_clave():
    if not ARCHIVO_CLAVE.exists():
        sys.exit(f"No encontré la clave privada en {ARCHIVO_CLAVE}. "
                 "Si es la primera vez, usa: nueva-clave")
    privada = bytes.fromhex(ARCHIVO_CLAVE.read_text(encoding="ascii").split()[0])
    publica = ed25519.clave_publica(privada)
    if publica != donaciones.CLAVE_PUBLICA:
        print("Atención: esta clave privada no corresponde a la clave pública del programa "
              "(asistente/donaciones.py). Los códigos no servirán.")
    return privada


def nueva_clave():
    if ARCHIVO_CLAVE.exists():
        sys.exit(f"Ya existe una clave en {ARCHIVO_CLAVE}. No la reemplazo.")
    CARPETA_CLAVES.mkdir(exist_ok=True)
    privada = os.urandom(32)
    ARCHIVO_CLAVE.write_text(privada.hex() + "\n", encoding="ascii")
    publica = ed25519.clave_publica(privada)
    print(f"Clave privada guardada en: {ARCHIVO_CLAVE}")
    print(f"Clave pública (va en asistente/donaciones.py, CLAVE_PUBLICA): {publica.hex()}")
    return publica


def copiar(texto):
    if sys.platform == "win32":
        subprocess.run(["clip"], input=texto.encode("ascii"), check=False)
        return True
    return False


def crear(tipo):
    tipo = tipo.upper()
    if tipo not in donaciones.TIPOS:
        sys.exit("El tipo debe ser D (donación), P (pago) o E (institución o empresa).")
    codigo = donaciones.crear_codigo(leer_clave(), tipo)
    print(codigo)
    if copiar(codigo):
        print("Código copiado al portapapeles.")
    return codigo


def preguntar():
    print("Tipo de código: D donación, P pago, E institución o empresa.")
    tipo = input("Escribe la letra y aprieta Enter: ").strip() or "D"
    crear(tipo)


def revisar(texto):
    info = donaciones.leer_codigo(texto)
    if info:
        print(f"Válido: {donaciones.TIPOS[info['tipo']]}, creado el {info['fecha']}, número {info['id']}.")
    else:
        print("No es válido.")
    return info


def main(argv):
    if not argv:
        preguntar()
    elif argv[0] == "nueva-clave":
        nueva_clave()
    elif argv[0] == "codigo":
        crear(argv[1] if len(argv) > 1 else "D")
    elif argv[0] == "revisar" and len(argv) > 1:
        revisar(" ".join(argv[1:]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
