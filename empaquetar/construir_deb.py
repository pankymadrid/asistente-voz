# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arma el paquete .deb para Debian 13 Trixie, desde Windows y sin herramientas
de Debian: el formato .deb es un archivo "ar" con dos archivos "tar" dentro.

Uso, desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe empaquetar\\construir_deb.py

Antes hay que descargar (una sola vez) las piezas que Debian no trae, en
construccion\\linux-ruedas (ver arquitectura.md):
    vosk-0.3.45 para manylinux x86_64, sounddevice-0.5.6 (py3-none-any) y srt-3.5.3.

En Debian se instala con:
    sudo apt install ./asistente-voz_VERSION-1_amd64.deb

SIN PROBAR en Debian todavía: se armó en Windows.
"""

import gzip
import hashlib
import io
import re
import sys
import tarfile
import time
import zipfile
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
RUEDAS = PROYECTO / "construccion" / "linux-ruedas"
SALIDA = PROYECTO / "dist"
DESTINO = "opt/asistente-voz"
FECHA = int(time.time())

ARCHIVOS = ["iniciar.pyw", "ordenes.ini", "proyecto.ini", "COPYING", "CREDITOS.md",
            "LICENCIAS.md", "PRIVACIDAD.md", "PERMISOS.txt"]
CARPETAS = ["asistente", "sonidos", "licencias", "modelos"]
NO_INCLUIR = ("__pycache__", ".pyc", "clave-privada", "claves-privadas", ".dll", ".exe")

DEPENDENCIAS = [
    "python3 (>= 3.11)", "python3-wxgtk4.0", "python3-numpy", "python3-cffi",
    "python3-requests", "python3-tqdm", "python3-xlib", "libportaudio2",
    "speech-dispatcher", "pkexec | policykit-1", "xdg-user-dirs", "xdg-utils",
    "pulseaudio-utils | alsa-utils",
]
RECOMIENDA = ["orca"]

DESCRIPCION = """Asistente de voz accesible para personas ciegas
 Escucha órdenes por voz mientras se mantiene apretada una tecla (doble toque
 en Control derecho), las entiende sin internet con Vosk y responde por Orca
 o por speech-dispatcher.
 .
 Tecla para hablar: usa la extensión RECORD de X11 para ver las teclas de todo
 el escritorio. Así no hace falta agregar tu usuario al grupo "input" (que
 daría acceso a todos los teclados y ratones). Funciona en sesiones X11, como
 Cinnamon y XFCE; no en Wayland.
 .
 Software libre, GPL 2 o posterior. Las donaciones son voluntarias."""

POSTINST = """#!/bin/sh
set -e
cat <<'FIN'

Asistente de voz instalado.

Tecla para hablar: el asistente usa la extensión RECORD de X11 para ver las
teclas de todo el escritorio. No se agregó tu usuario a ningún grupo. Funciona
en sesiones X11 (Cinnamon, XFCE); no en Wayland.

Para abrirlo: busca "Asistente de voz" en el menú, o escribe asistente-voz.
Modo texto, para probar: asistente-voz-texto

FIN
exit 0
"""

PRERM = """#!/bin/sh
set -e
# Borra los archivos que Python crea al ejecutarse como superusuario.
find /opt/asistente-voz -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
exit 0
"""

LANZADOR = """#!/bin/sh
# Asistente de voz accesible. GPL 2 o posterior.
export PYTHONPATH="/opt/asistente-voz/vendor${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 /opt/asistente-voz/iniciar.pyw %s"$@"
"""

ESCRITORIO = """[Desktop Entry]
Type=Application
Name=Asistente de voz
Comment=Asistente de voz accesible
Exec=/usr/bin/asistente-voz
Icon=audio-input-microphone
Terminal=false
Categories=Accessibility;Utility;
"""

COPYRIGHT = """Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: asistente-voz

Files: *
Copyright: 2026 Punky y colaboradores
License: GPL-2+

Files: opt/asistente-voz/vendor/vosk/* opt/asistente-voz/modelos/*
Copyright: Alpha Cephei Inc., AC Technologies LLC
License: Apache-2.0

Files: opt/asistente-voz/vendor/sounddevice.py opt/asistente-voz/vendor/_sounddevice.py
Copyright: Matthias Geier
License: MIT

Files: opt/asistente-voz/vendor/srt.py
Copyright: Chris Down
License: MIT

License: GPL-2+
 On Debian systems, see /usr/share/common-licenses/GPL-2.
 The full text is also in /opt/asistente-voz/COPYING.

License: Apache-2.0
 On Debian systems, see /usr/share/common-licenses/Apache-2.0.

License: MIT
 See /opt/asistente-voz/licencias.
"""


def version():
    texto = (PROYECTO / "asistente" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'VERSION = "([^"]+)"', texto).group(1)


def mantenedor():
    return "Punky <punky@asistente.local>"


class Paquete:
    """Junta los archivos del paquete: ruta dentro del paquete -> (datos, permisos)."""

    def __init__(self):
        self.archivos = {}

    def agregar(self, ruta, datos, permisos=0o644):
        if isinstance(datos, str):
            datos = datos.encode("utf-8")
        self.archivos[ruta] = (datos, permisos)

    def agregar_archivo(self, ruta, origen, permisos=0o644):
        self.agregar(ruta, Path(origen).read_bytes(), permisos)

    def agregar_carpeta(self, ruta, origen):
        for p in sorted(Path(origen).rglob("*")):
            if p.is_file() and not any(x in str(p).lower() for x in NO_INCLUIR):
                self.agregar(f"{ruta}/{p.relative_to(origen).as_posix()}", p.read_bytes())

    def tar(self, compresion):
        memoria = io.BytesIO()
        with tarfile.open(fileobj=memoria, mode=f"w:{compresion}", format=tarfile.GNU_FORMAT) as t:
            carpetas = set()
            for ruta in self.archivos:
                partes = ruta.split("/")[:-1]
                for i in range(1, len(partes) + 1):
                    carpetas.add("/".join(partes[:i]))
            for c in sorted(carpetas):
                info = tarfile.TarInfo("./" + c)
                info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, FECHA
                info.uname = info.gname = "root"
                t.addfile(info)
            for ruta, (datos, permisos) in sorted(self.archivos.items()):
                info = tarfile.TarInfo("./" + ruta)
                info.size, info.mode, info.mtime = len(datos), permisos, FECHA
                info.uname = info.gname = "root"
                t.addfile(info, io.BytesIO(datos))
        return memoria.getvalue()


def ar(miembros):
    """Archivo "ar" (el formato exterior del .deb)."""
    salida = bytearray(b"!<arch>\n")
    for nombre, datos in miembros:
        cabecera = (nombre.ljust(16) + str(FECHA).ljust(12) + "0".ljust(6) + "0".ljust(6)
                    + "100644".ljust(8) + str(len(datos)).ljust(10) + "`\n")
        salida += cabecera.encode("ascii") + datos
        if len(datos) % 2:
            salida += b"\n"
    return bytes(salida)


def leer_ar(datos):
    """Lee un archivo "ar" (para las pruebas): [(nombre, datos)]."""
    if not datos.startswith(b"!<arch>\n"):
        raise ValueError("No es un archivo ar")
    i, miembros = 8, []
    while i < len(datos):
        cabecera = datos[i:i + 60]
        nombre = cabecera[:16].decode().strip().rstrip("/")
        tamano = int(cabecera[48:58].decode().strip())
        miembros.append((nombre, datos[i + 60:i + 60 + tamano]))
        i += 60 + tamano + (tamano % 2)
    return miembros


def agregar_dependencias_python(paquete):
    """vosk (con libvosk.so), sounddevice y srt van en /opt/asistente-voz/vendor."""
    vendor = f"{DESTINO}/vendor"
    ruedas = {"vosk": "vosk-0.3.45-*.whl", "sounddevice": "sounddevice-0.5.6-py3-none-any.whl"}
    for nombre, patron in ruedas.items():
        encontradas = sorted(RUEDAS.glob(patron))
        if not encontradas:
            raise SystemExit(f"Falta {patron} en {RUEDAS}. Ver la ayuda de este archivo.")
        with zipfile.ZipFile(encontradas[0]) as z:
            for miembro in z.namelist():
                if miembro.endswith("/") or ".dist-info/" in miembro and not miembro.endswith("LICENSE"):
                    continue
                permisos = 0o755 if miembro.endswith(".so") else 0o644
                paquete.agregar(f"{vendor}/{miembro}", z.read(miembro), permisos)
    fuentes = sorted(RUEDAS.glob("srt-3.5.3.tar.gz"))
    if not fuentes:
        raise SystemExit(f"Falta srt-3.5.3.tar.gz en {RUEDAS}.")
    with tarfile.open(fuentes[0]) as t:
        paquete.agregar(f"{vendor}/srt.py", t.extractfile("srt-3.5.3/srt.py").read())
        paquete.agregar(f"{vendor}/srt-LICENSE", t.extractfile("srt-3.5.3/LICENSE").read())


def armar(salida=SALIDA):
    v = version()
    datos = Paquete()
    for nombre in ARCHIVOS:
        datos.agregar_archivo(f"{DESTINO}/{nombre}", PROYECTO / nombre,
                              0o755 if nombre.endswith(".pyw") else 0o644)
    for carpeta in CARPETAS:
        datos.agregar_carpeta(f"{DESTINO}/{carpeta}", PROYECTO / carpeta)
    agregar_dependencias_python(datos)
    datos.agregar("usr/bin/asistente-voz", LANZADOR % "", 0o755)
    datos.agregar("usr/bin/asistente-voz-texto", LANZADOR % "--texto ", 0o755)
    datos.agregar("usr/share/applications/asistente-voz.desktop", ESCRITORIO)
    datos.agregar("usr/share/doc/asistente-voz/copyright", COPYRIGHT)
    datos.agregar("usr/share/doc/asistente-voz/changelog.Debian.gz", gzip.compress(
        f"asistente-voz ({v}-1) unstable; urgency=low\n\n  * Primera versión para Debian.\n\n"
        f" -- {mantenedor()}  {time.strftime('%a, %d %b %Y %H:%M:%S +0000', time.gmtime(FECHA))}\n"
        .encode("utf-8"), mtime=0))

    tamano_kb = sum(len(d) for d, _ in datos.archivos.values()) // 1024 + 1
    control = Paquete()
    control.agregar("control", (
        f"Package: asistente-voz\nVersion: {v}-1\nSection: utils\nPriority: optional\n"
        f"Architecture: amd64\nMaintainer: {mantenedor()}\nInstalled-Size: {tamano_kb}\n"
        f"Depends: {', '.join(DEPENDENCIAS)}\nRecommends: {', '.join(RECOMIENDA)}\n"
        f"Description: {DESCRIPCION}\n"))
    control.agregar("md5sums", "".join(
        f"{hashlib.md5(d).hexdigest()}  {ruta}\n" for ruta, (d, _) in sorted(datos.archivos.items())))
    control.agregar("postinst", POSTINST, 0o755)
    control.agregar("prerm", PRERM, 0o755)

    deb = ar([("debian-binary", b"2.0\n"), ("control.tar.gz", control.tar("gz")),
              ("data.tar.xz", datos.tar("xz"))])
    salida.mkdir(parents=True, exist_ok=True)
    archivo = salida / f"asistente-voz_{v}-1_amd64.deb"
    archivo.write_bytes(deb)
    return archivo


if __name__ == "__main__":
    print(f"Paquete listo: {armar()}")
    sys.exit(0)
