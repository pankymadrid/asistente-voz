# Kuruf, asistente de voz accesible (nombre provisorio)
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
    sudo apt install ./kuruf_VERSION-1_amd64.deb

Desde 0.2.5 el paquete se llama "kuruf" (nombre provisorio). Reemplaza al paquete
anterior "asistente-voz" (Replaces, Conflicts y Provides), así que no quedan los dos.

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
DESTINO = "opt/kuruf"
PAQUETE = "kuruf"
PAQUETE_VIEJO = "asistente-voz"
# Tamaños estándar de íconos de aplicación en Linux (hicolor). Los PNG están en iconos.
TAMANOS_ICONO = (16, 24, 32, 48, 64, 128, 256)
FECHA = int(time.time())

ARCHIVOS = ["iniciar.pyw", "ordenes.ini", "proyecto.ini", "COPYING", "CREDITOS.md",
            "LICENCIAS.md", "PRIVACIDAD.md", "PERMISOS.txt",
            "chistes.ini", "recetas.ini", "manifiesto.txt",
            # Nuevos en 0.2.4: textos en español e inglés, y órdenes en inglés.
            "textos_es.ini", "textos_en.ini", "ordenes_en.ini",
            # Nuevo en 0.2.10: lugares del sistema.
            "lugares.ini"]
CARPETAS = ["asistente", "sonidos", "licencias", "modelos", "iconos", "diccionarios"]  # 0.2.8: diccionarios
NO_INCLUIR = ("__pycache__", ".pyc", "clave-privada", "claves-privadas", ".dll", ".exe")

DEPENDENCIAS = [
    "python3 (>= 3.11)", "python3-wxgtk4.0", "python3-numpy", "python3-cffi",
    "python3-requests", "python3-tqdm", "python3-xlib", "libportaudio2",
    "speech-dispatcher", "pkexec | policykit-1", "xdg-user-dirs", "xdg-utils",
    "pulseaudio-utils | wireplumber | alsa-utils",  # 0.2.10: wpctl (wireplumber) si no hay pactl
    # Nuevo en 0.2.3: fechas dichas de forma general (licencia BSD).
    "python3-dateparser",
]
# speech-dispatcher va en Depends (más fuerte que Recommends): sin él el asistente no habla.
# xclip sirve para "lee la selección" y "lee lo copiado".
# libsecret-tools (secret-tool) guarda las claves de IA cifradas en el llavero (0.2.3).
# 0.2.6: xdotool escribe el dictado; python3-pyatspi revisa si el foco es una casilla de texto;
# plocate busca archivos; network-manager (nmcli) y bluez (bluetoothctl) para redes y Bluetooth.
RECOMIENDA = ["orca", "xclip | xsel", "libsecret-tools", "xdotool", "python3-pyatspi", "plocate",
              "network-manager", "bluez",
              # 0.2.11: wmctrl pone las ventanas de Kuruf al frente; pactl cambia micrófono y salida.
              "wmctrl", "pulseaudio-utils"]

DESCRIPCION = """Kuruf, asistente de voz accesible para personas ciegas
 Escucha órdenes por voz mientras se mantiene apretada una tecla (doble toque
 en Control derecho), las entiende sin internet con Vosk y responde por Orca
 o por speech-dispatcher.
 .
 Tecla para hablar: usa la extensión RECORD de X11 para ver las teclas de todo
 el escritorio, y XGrabKey para que los atajos no lleguen al programa del frente.
 Así no hace falta agregar tu usuario al grupo "input" (que daría acceso a todos
 los teclados y ratones). Funciona en sesiones X11, como MATE, Cinnamon y XFCE;
 no en Wayland.
 .
 Kuruf es un nombre provisorio: viene del mapudungun "kürüf", viento.
 Software libre, GPL 2 o posterior. Las donaciones son voluntarias."""

POSTINST = """#!/bin/sh
set -e
cat <<'FIN'

Kuruf instalado.

Tecla para hablar: Kuruf usa la extensión RECORD de X11 para ver las
teclas de todo el escritorio. No se agregó tu usuario a ningún grupo. Funciona
en sesiones X11 (MATE, Cinnamon, XFCE); no en Wayland.
Tus datos (~/.config/kuruf) no se tocan al instalar, actualizar ni desinstalar.

Para abrirlo: busca "Kuruf" en el menú, o escribe kuruf.
Modo texto, para probar: kuruf-texto

FIN
exit 0
"""

# 0.2.7: el paquete NUNCA toca los datos personales (~/.config/kuruf), ni con "apt remove" ni con
# "apt purge": no hay postrm, y dpkg no borra nada de las carpetas personales. Lo dice el LEEME.
PRERM = """#!/bin/sh
set -e
# Borra los archivos que Python crea al ejecutarse como superusuario.
find /opt/kuruf -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
exit 0
"""

LANZADOR = """#!/bin/sh
# Kuruf, asistente de voz accesible. GPL 2 o posterior.
export PYTHONPATH="/opt/kuruf/vendor${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 /opt/kuruf/iniciar.pyw %s"$@"
"""

ESCRITORIO = """[Desktop Entry]
Type=Application
Name=Kuruf
GenericName=Asistente de voz
Comment=Kuruf, asistente de voz accesible
Exec=/usr/bin/kuruf
Icon=kuruf
Terminal=false
Categories=Accessibility;Utility;
"""

COPYRIGHT = """Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: kuruf

Files: *
Copyright: 2026 Punky y colaboradores
License: GPL-2+

Files: opt/kuruf/vendor/vosk/* opt/kuruf/modelos/*
Copyright: Alpha Cephei Inc., AC Technologies LLC
License: Apache-2.0

Files: opt/kuruf/vendor/sounddevice.py opt/kuruf/vendor/_sounddevice.py
Copyright: Matthias Geier
License: MIT

Files: opt/kuruf/vendor/srt.py
Copyright: Chris Down
License: MIT

Files: opt/kuruf/iconos/* usr/share/icons/hicolor/*/apps/kuruf.png
Copyright: 2026 Punky y colaboradores
License: CC0-1.0

License: GPL-2+
 On Debian systems, see /usr/share/common-licenses/GPL-2.
 The full text is also in /opt/kuruf/COPYING.

License: Apache-2.0
 On Debian systems, see /usr/share/common-licenses/Apache-2.0.

License: MIT
 See /opt/kuruf/licencias.

License: CC0-1.0
 On Debian systems, see /usr/share/common-licenses/CC0-1.0.
"""


CAMBIOS = {"0.2.11": "Kuruf 0.2.11: Linux igual a Windows (teclado con RECORD y XGrabKey, voz como Orca)."}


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
    """vosk (con libvosk.so), sounddevice y srt van en /opt/kuruf/vendor."""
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
    datos.agregar(f"usr/bin/{PAQUETE}", LANZADOR % "", 0o755)
    datos.agregar(f"usr/bin/{PAQUETE}-texto", LANZADOR % "--texto ", 0o755)
    datos.agregar(f"usr/share/applications/{PAQUETE}.desktop", ESCRITORIO)
    # 0.2.5: el ícono (la letra K) en los tamaños estándar, para el menú y el .desktop.
    for lado in TAMANOS_ICONO:
        datos.agregar_archivo(f"usr/share/icons/hicolor/{lado}x{lado}/apps/{PAQUETE}.png",
                              PROYECTO / "iconos" / f"kuruf-{lado}.png")
    datos.agregar(f"usr/share/doc/{PAQUETE}/copyright", COPYRIGHT)
    datos.agregar(f"usr/share/doc/{PAQUETE}/changelog.Debian.gz", gzip.compress(
        f"{PAQUETE} ({v}-1) unstable; urgency=low\n\n"
        f"  * {CAMBIOS.get(v, 'Nueva versión de Kuruf.')}\n\n"
        f" -- {mantenedor()}  {time.strftime('%a, %d %b %Y %H:%M:%S +0000', time.gmtime(FECHA))}\n"
        .encode("utf-8"), mtime=0))

    tamano_kb = sum(len(d) for d, _ in datos.archivos.values()) // 1024 + 1
    control = Paquete()
    control.agregar("control", (
        f"Package: {PAQUETE}\nVersion: {v}-1\nSection: utils\nPriority: optional\n"
        f"Architecture: amd64\nMaintainer: {mantenedor()}\nInstalled-Size: {tamano_kb}\n"
        f"Depends: {', '.join(DEPENDENCIAS)}\nRecommends: {', '.join(RECOMIENDA)}\n"
        f"Replaces: {PAQUETE_VIEJO}\nConflicts: {PAQUETE_VIEJO}\nProvides: {PAQUETE_VIEJO}\n"
        f"Description: {DESCRIPCION}\n"))
    control.agregar("md5sums", "".join(
        f"{hashlib.md5(d).hexdigest()}  {ruta}\n" for ruta, (d, _) in sorted(datos.archivos.items())))
    control.agregar("postinst", POSTINST, 0o755)
    control.agregar("prerm", PRERM, 0o755)

    deb = ar([("debian-binary", b"2.0\n"), ("control.tar.gz", control.tar("gz")),
              ("data.tar.xz", datos.tar("xz"))])
    salida.mkdir(parents=True, exist_ok=True)
    archivo = salida / f"{PAQUETE}_{v}-1_amd64.deb"
    archivo.write_bytes(deb)
    return archivo


# ------------------------------------------------------------ carpeta para pendrive

INSTALAR_SH = r"""#!/bin/sh
# Kuruf, asistente de voz accesible. GPL 2 o posterior.
# Instalador para Debian 13 Trixie desde un pendrive. Habla desde el inicio con
# speech-dispatcher (spd-say) o espeak-ng, explica cada paso y pide la contraseña
# de superusuario con pkexec para instalar el paquete .deb.
# Si Orca está funcionando, no habla con otra voz: Orca ya lee lo que se escribe aquí.
# 0.2.7: si no funciona ninguna voz, avisa con pitidos. Todo queda anotado en el registro
# ~/kuruf-instalador.log. Desde un pendrive de Windows (FAT32, exFAT o NTFS) el doble clic
# muchas veces no funciona; la alternativa es la terminal (Control + Alt + T):
#     bash /media/*/*/instalar-asistente.sh

cd "$(dirname "$0")" || exit 1
CARPETA=$(pwd)
# 0.2.10: sort -V ordena por versión (0.2.10 va después de 0.2.9); sort solo ordenaba como texto.
DEB=$(ls kuruf_*_amd64.deb 2>/dev/null | sort -V | tail -n 1)
ULTIMO=""
VOZ=""
REGISTRO="${HOME:-/tmp}/kuruf-instalador.log"

anotar() {
    printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S' 2>/dev/null)" "$1" >> "$REGISTRO" 2>/dev/null
}

# Un pitido: con el sistema de sonido si se puede; si no, el timbre de la terminal.
pitido() {
    for sonido in /usr/share/sounds/freedesktop/stereo/bell.oga \
                  /usr/share/sounds/freedesktop/stereo/complete.oga; do
        if [ -f "$sonido" ] && command -v paplay >/dev/null 2>&1; then
            paplay "$sonido" 2>/dev/null && return
        fi
    done
    if command -v canberra-gtk-play >/dev/null 2>&1; then
        canberra-gtk-play -i bell 2>/dev/null && return
    fi
    printf '\a'
}

# Tres pitidos: "no hay voz". Se repiten en cada mensaje importante.
pitidos() {
    pitido; sleep 0.3; pitido; sleep 0.3; pitido
}

hablar_con() {
    case "$1" in
        spd-say) spd-say -w -l es -- "$2" 2>/dev/null ;;
        espeak-ng) espeak-ng -v es -- "$2" 2>/dev/null ;;
        espeak) espeak -v es -- "$2" 2>/dev/null ;;
        *) return 1 ;;
    esac
}

decir() {
    ULTIMO="$1"
    printf '\n%s\n' "$1"
    anotar "DICE: $1"
    if pgrep -x orca >/dev/null 2>&1; then
        return
    fi
    # La primera vez se prueba cada voz, en orden; después se usa la que funcionó.
    if [ -z "$VOZ" ]; then
        for voz in spd-say espeak-ng espeak; do
            if command -v "$voz" >/dev/null 2>&1 && hablar_con "$voz" "$1"; then
                VOZ="$voz"
                anotar "Voz: $voz"
                return
            fi
        done
        VOZ="ninguna"
        anotar "No funciona ninguna voz (spd-say, espeak-ng ni espeak). Aviso con pitidos."
        printf '\nNo encontré ninguna voz. Te aviso con pitidos. El registro está en %s\n' "$REGISTRO"
        pitidos
        return
    fi
    if [ "$VOZ" = "ninguna" ]; then
        pitido
        return
    fi
    hablar_con "$VOZ" "$1" || pitido
}

# preguntar "texto": devuelve 0 si la respuesta es sí.
preguntar() {
    decir "$1 Escribe s y aprieta Enter para sí. Solo Enter para no. Para repetir, r y Enter."
    while true; do
        read -r respuesta || return 1
        case "$respuesta" in
            r|R) decir "$ULTIMO" ;;
            s|S|si|sí|Si|Sí|SI|SÍ) return 0 ;;
            *) return 1 ;;
        esac
    done
}

terminar() {
    decir "$1 Aprieta Enter para cerrar esta ventana."
    if [ "$VOZ" = "ninguna" ] && [ "${2:-0}" -ne 0 ]; then
        pitidos
    fi
    anotar "Fin, código ${2:-0}"
    read -r _
    exit "${2:-0}"
}

# 0.2.8: diseño para baja visión, como Kuruf: fondo morado oscuro y letras blancas en negrita.
# Con el contraste alto del escritorio activado se dejan los colores del sistema.
colores_kuruf() {
    alto=$(gsettings get org.gnome.desktop.a11y.interface high-contrast 2>/dev/null)
    if [ "$alto" = "true" ] || [ ! -t 1 ]; then
        return
    fi
    printf '\033]11;#1a0830\007\033]10;#ffffff\007\033]12;#ffff00\007\033[1m'
    clear 2>/dev/null
    trap 'printf "\033]111\007\033]110\007\033]112\007\033[0m"' EXIT
}
colores_kuruf

anotar "Inicio del instalador en: $CARPETA"

decir "Bienvenida al instalador de Kuruf, el asistente de voz accesible, para Debian 13. Para agrandar la letra de esta ventana, aprieta Control más Shift más la tecla más. Te voy a explicar cada paso. En cada pregunta: s y Enter para sí; Enter solo para no; r y Enter para repetir."

if [ -z "$DEB" ]; then
    terminar "No encontré el paquete kuruf punto deb en esta carpeta. Copia la carpeta completa del pendrive." 1
fi

if ! pgrep -x orca >/dev/null 2>&1 && command -v orca >/dev/null 2>&1; then
    if preguntar "No hay un lector de pantalla funcionando. ¿Quieres que active Orca, el lector de pantalla de Linux?"; then
        gsettings set org.gnome.desktop.a11y.applications screen-reader-enabled true 2>/dev/null
        gsettings set org.cinnamon.desktop.a11y.applications screen-reader-enabled true 2>/dev/null
        (orca --replace >/dev/null 2>&1 &)
        sleep 3
        decir "Activé Orca. Desde ahora él te lee esta ventana."
    fi
fi

if ! preguntar "Voy a instalar Kuruf. Necesita internet, para bajar algunas piezas de Debian, y la contraseña de superusuario, o sea la de administrador. ¿Sigo?"; then
    terminar "No instalé nada."
fi

decir "Ahora el sistema te pedirá la contraseña. Puede aparecer una ventana, con el cursor ya en el campo de la contraseña, o puede pedirla aquí mismo. Escríbela y aprieta Enter. Mientras la escribes no se ve nada: es normal."

if command -v pkexec >/dev/null 2>&1; then
    pkexec apt-get install -y "$CARPETA/$DEB"
    resultado=$?
else
    sudo apt-get install -y "$CARPETA/$DEB"
    resultado=$?
fi

anotar "apt-get install terminó con código $resultado"
if [ "$resultado" -ne 0 ]; then
    terminar "No se pudo instalar. Puede ser la contraseña, o que no hay internet. Puedes volver a intentarlo, o usar el comando que está en el archivo LEEME punto t x t." 1
fi

decir "Listo: Kuruf quedó instalado. Para abrirlo después, búscalo en el menú como Kuruf."
if ! pgrep -x orca >/dev/null 2>&1 && command -v orca >/dev/null 2>&1; then
    if preguntar "Con la instalación llegó Orca, el lector de pantalla. ¿Quieres activarlo ahora?"; then
        gsettings set org.gnome.desktop.a11y.applications screen-reader-enabled true 2>/dev/null
        gsettings set org.cinnamon.desktop.a11y.applications screen-reader-enabled true 2>/dev/null
        (orca --replace >/dev/null 2>&1 &)
        sleep 3
    fi
fi
if preguntar "¿Abro Kuruf ahora?"; then
    (nohup kuruf >/dev/null 2>&1 &)
    sleep 2
fi
terminar "Terminé."
"""

INSTALAR_DESKTOP = """# Si el doble clic no funciona (pasa en pendrives formateados para Windows,
# porque Linux no da permiso para ejecutar ahí), usa la terminal:
# aprieta Control + Alt + T y escribe:
#     bash /media/*/*/instalar-asistente.sh
# Si la carpeta está más adentro del pendrive, escribe:
#     bash "$(find /media -name instalar-asistente.sh | head -n 1)"
[Desktop Entry]
Type=Application
Name=Instalar Kuruf
Comment=Instala Kuruf, el asistente de voz accesible (habla desde el inicio)
Exec=sh -c 'exec sh "$(dirname "$1")/instalar-asistente.sh"' instalar %k
Icon=system-software-install
Terminal=true
Categories=Accessibility;
"""

LEEME = """KURUF {v}, ASISTENTE DE VOZ ACCESIBLE, PARA DEBIAN 13 TRIXIE
Software libre, GPL 2 o posterior.
Kuruf es un nombre provisorio: viene del mapudungun "kürüf", viento.

CÓMO INSTALAR
1. Abre esta carpeta del pendrive.
2. Abre con doble clic el archivo "instalar-asistente" (Instalar Kuruf).
   Se abre una terminal que habla, explica cada paso y pide la contraseña de
   superusuario (la de administrador).
   - Si el escritorio pregunta si confías en el lanzador, elige "Confiar y lanzar".
   - Si pregunta qué hacer con el archivo, elige "Ejecutar en una terminal".
   - Si no se abre, usa la terminal (lo de abajo).
3. Hace falta internet: Debian baja algunas piezas que Kuruf necesita.
4. Si ya tenías instalado el "Asistente de voz" (paquete asistente-voz), Kuruf lo
   reemplaza y copia tu configuración la primera vez que se abre.

SI EL DOBLE CLIC NO FUNCIONA (LO MÁS SIMPLE)
En un pendrive formateado para Windows (FAT32, exFAT o NTFS), Linux muchas veces
no deja abrir el instalador con doble clic. Entonces:
1. Copia estos archivos directamente en el pendrive, no dentro de otra carpeta.
2. Aprieta Control + Alt + T: se abre la terminal.
3. Escribe esto, con los asteriscos, y aprieta Enter:

    bash /media/*/*/instalar-asistente.sh

   Los asteriscos reemplazan tu nombre de usuario y el nombre del pendrive:
   no hace falta saberlos, y funciona aunque tengan espacios.
Si dejaste los archivos dentro de una carpeta del pendrive, escribe en cambio:

    bash "$(find /media -name instalar-asistente.sh | head -n 1)"

Si no se escucha ninguna voz, el instalador avisa con tres pitidos y anota todo
en el archivo kuruf-instalador.log, en tu carpeta personal.

OTRO COMANDO DE RESPALDO, SIN EL INSTALADOR QUE HABLA
Abre una terminal en esta carpeta (clic derecho en la carpeta, "Abrir en una
terminal") y escribe:

    sudo apt install ./kuruf_{v}-1_amd64.deb

Escribe tu contraseña y aprieta Enter (mientras la escribes no se ve nada).
Si aparece un aviso que dice "Download is performed unsandboxed as root" (la
descarga se hace sin aislamiento como superusuario), no es un error: pasa porque
el archivo está en un pendrive.

Otra forma de abrir el instalador que habla, por terminal:

    sh instalar-asistente.sh

DESPUÉS DE INSTALAR
- Abre "Kuruf" desde el menú, o escribe: kuruf
- La tecla para hablar es Control derecho: tócala dos veces y mantenla apretada
  mientras hablas.
- El paquete recomienda Orca (lector de pantalla), speech-dispatcher (voz) y
  xclip (para leer lo marcado y lo copiado). Al primer inicio, si no hay lector
  de pantalla funcionando, Kuruf ofrece activar Orca.
- La tecla para hablar funciona en sesiones X11 (Cinnamon, XFCE), no en Wayland.

DESINSTALAR
- Escribe en la terminal: sudo apt remove kuruf
- Tus datos personales (configuración, agenda y nombre) quedan en la carpeta
  ~/.config/kuruf, por si vuelves a instalar Kuruf. Ni "apt remove" ni
  "apt purge" los borran: purge solo borra archivos del sistema, nunca los de
  tu carpeta personal. Si quieres borrarlos tú, escribe: rm -r ~/.config/kuruf
"""


def armar_pendrive(deb, salida=SALIDA):
    """Carpeta lista para copiar a un pendrive: el .deb, el instalador que habla y LEEME.txt."""
    import shutil

    v = version()
    carpeta = salida / "pendrive-linux"
    carpeta.mkdir(parents=True, exist_ok=True)
    viejos = [p.name for p in carpeta.glob("*_amd64.deb") if p.name != deb.name]
    if viejos:  # no se borran solos: avisar para que alguien los saque a mano
        print(f"Atención: en {carpeta} quedan paquetes de otras versiones: {', '.join(viejos)}")
    shutil.copy2(deb, carpeta / deb.name)
    # Saltos de línea de Linux (LF), aunque se arme en Windows.
    (carpeta / "instalar-asistente.sh").write_bytes(INSTALAR_SH.encode("utf-8"))
    (carpeta / "instalar-asistente.desktop").write_bytes(INSTALAR_DESKTOP.encode("utf-8"))
    (carpeta / "LEEME.txt").write_bytes(LEEME.format(v=v).encode("utf-8"))
    return carpeta


# ------------------------------------------------------------ 0.2.11: instalador de doble clic

INSTALAR_KURUF_SH = r"""#!/bin/bash
# instalar-kuruf.sh de Kuruf 0.2.11 para Debian 13 (MATE). GPL 2 o posterior.
# Habla cada paso en voz alta, pide la contraseña UNA sola vez, instala lo que falte,
# instala o actualiza Kuruf, lo deja en el inicio de la sesión y lo abre.
# NUNCA borra tus datos (~/.config/kuruf): antes de instalar hace una copia de respaldo.
# Uso: doble clic en instalar-kuruf.desktop, o en la terminal (Control + Alt + T):
#     bash /media/*/*/instalar-kuruf.sh
# Registro: ~/kuruf-instalador.log

if [ "$(id -u)" -eq 0 ]; then
    echo "Abre el instalador sin sudo: bash instalar-kuruf.sh"
    exit 1
fi
cd "$(dirname "$(readlink -f "$0")")" || exit 1
CARPETA="$(pwd)"
DEB="$(ls kuruf_*_amd64.deb 2>/dev/null | sort -V | tail -n 1)"
REGISTRO="$HOME/kuruf-instalador.log"
DATOS="$HOME/.config/kuruf"
AUTO="$HOME/.config/autostart/kuruf.desktop"
DEPENDENCIAS="python3-xlib python3-wxgtk4.0 python3-numpy python3-pyatspi speech-dispatcher wmctrl xdotool xclip pulseaudio-utils libportaudio2"
VOZ=""
MANTENER=""
TMPK=""
trap '[ -n "$MANTENER" ] && kill "$MANTENER" 2>/dev/null; [ -n "$TMPK" ] && rm -rf "$TMPK"' EXIT

anotar() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" >> "$REGISTRO"; }
pitido() { printf '\a'; sleep 0.3; }

# La misma voz y velocidad que Orca, si Poto ya las dejó en voz.conf.
SPD_RATE=0; SPD_PITCH=0; SPD_MODULO=""
[ -f "$HOME/.config/poto/voz.conf" ] && . "$HOME/.config/poto/voz.conf" 2>/dev/null
elegir_voz() {
    if command -v spd-say >/dev/null 2>&1 && timeout 15 spd-say -w -l es "Hola" >/dev/null 2>&1; then
        VOZ="spd"
        if [ -n "$SPD_MODULO" ] && ! spd-say -O 2>/dev/null | grep -qix "$SPD_MODULO"; then SPD_MODULO=""; fi
    elif command -v espeak-ng >/dev/null 2>&1; then
        VOZ="espeak"
    fi
    anotar "Voz: ${VOZ:-ninguna}"
}
decir() {
    echo "$1"
    anotar "DICE: $1"
    case "$VOZ" in
        spd) if [ -n "$SPD_MODULO" ]; then
                 timeout 60 spd-say -w -l es -o "$SPD_MODULO" -r "$SPD_RATE" -p "$SPD_PITCH" -- "$1" >/dev/null 2>&1 || pitido
             else
                 timeout 60 spd-say -w -l es -- "$1" >/dev/null 2>&1 || pitido
             fi ;;
        espeak) timeout 60 espeak-ng -v es -- "$1" >/dev/null 2>&1 || pitido ;;
        *) pitido ;;
    esac
}
terminar() {
    decir "$1 Aprieta Enter para cerrar esta ventana."
    anotar "Fin, código ${2:-0}"
    read -r -t 600 _
    exit "${2:-0}"
}
kuruf_corre() { pgrep -u "$(id -u)" -f '/opt/kuruf/iniciar.pyw' >/dev/null 2>&1; }
contar_datos() { [ -d "$DATOS" ] && find "$DATOS" -type f 2>/dev/null | wc -l || echo 0; }

echo "=== Instalador de Kuruf $(date) ===" >> "$REGISTRO"
elegir_voz
decir "Hola Panky. Soy el instalador de Kuruf. Te digo cada paso en voz alta. Tus datos de Kuruf no se borran."

# 1. El paquete
if [ -z "$DEB" ]; then
    terminar "No encontré el paquete kuruf punto deb junto a este instalador. Copia los archivos completos al pendrive." 1
fi
NUEVA="$(dpkg-deb -f "$DEB" Version 2>/dev/null)"
ANTES="$(dpkg-query -W -f='${Version}' kuruf 2>/dev/null)"
anotar "Paquete: $DEB (versión $NUEVA). Instalada antes: ${ANTES:-ninguna}"
if [ -n "$ANTES" ]; then
    decir "Paso 1. Tienes Kuruf ${ANTES%-*}. Lo voy a actualizar a la versión ${NUEVA%-*}."
else
    decir "Paso 1. Voy a instalar Kuruf ${NUEVA%-*}."
fi

# 2. Respaldo de tus datos (nunca se borran)
N_ANTES="$(contar_datos)"
if [ -d "$DATOS" ]; then
    RESP="$HOME/.config/kuruf-respaldo-$(date '+%Y-%m-%d_%H%M')"
    if cp -a "$DATOS" "$RESP" 2>>"$REGISTRO"; then
        decir "Paso 2. Guardé una copia de tus datos de Kuruf, por si acaso. Son $N_ANTES archivos."
        anotar "Respaldo de datos: $RESP ($N_ANTES archivos)"
    else
        terminar "No pude copiar tus datos de Kuruf. Por seguridad no instalo nada." 1
    fi
else
    decir "Paso 2. Todavía no hay datos de Kuruf que respaldar."
fi

# 3. Contraseña, una sola vez
decir "Paso 3. Escribe tu contraseña de Debian y aprieta Enter. Mientras escribes no se escucha nada; es normal. La pido una sola vez."
while read -r -t 0.1 -n 1000 _basura 2>/dev/null; do :; done
if ! sudo -v; then
    terminar "No pude obtener el permiso. No instalé nada." 1
fi
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) &
MANTENER=$!

# 4. Cerrar el Kuruf que esté abierto (se vuelve a abrir al final)
if kuruf_corre; then
    decir "Paso 4. Cierro el Kuruf que está abierto, para cambiarlo por el nuevo."
    pkill -TERM -u "$(id -u)" -f '/opt/kuruf/iniciar.pyw' 2>/dev/null
    for i in 1 2 3 4 5 6 7 8 9 10; do kuruf_corre || break; sleep 1; done
    kuruf_corre && pkill -KILL -u "$(id -u)" -f '/opt/kuruf/iniciar.pyw' 2>/dev/null
else
    decir "Paso 4. Kuruf no estaba abierto."
fi

# 5. Instalar (dependencias y Kuruf juntos; apt baja lo que falte)
decir "Paso 5. Instalo Kuruf y lo que le falta. Puede tardar unos minutos y necesita internet."
TMPK="$(mktemp -d /tmp/kuruf-XXXXXX)"; chmod 755 "$TMPK"
cp "$DEB" "$TMPK/" && chmod 644 "$TMPK/$(basename "$DEB")"
instalar() { sudo env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=180 install -y "$TMPK/$(basename "$DEB")" $DEPENDENCIAS >> "$REGISTRO" 2>&1; }
if ! instalar; then
    decir "La primera vez no resultó. Actualizo la lista de paquetes y pruebo otra vez."
    sudo env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=180 update >> "$REGISTRO" 2>&1
    if ! instalar; then
        terminar "No se pudo instalar. Puede faltar internet. Quedó anotado en kuruf guion instalador punto log." 1
    fi
fi
AHORA="$(dpkg-query -W -f='${Version}' kuruf 2>/dev/null)"
anotar "Versión instalada ahora: $AHORA"
if [ "$AHORA" != "$NUEVA" ]; then
    terminar "Algo no cuadra: quedó instalada la versión $AHORA. Quedó anotado para Claude." 1
fi
N_DESPUES="$(contar_datos)"
anotar "Archivos de datos antes: $N_ANTES, después: $N_DESPUES"
if [ "$N_DESPUES" -lt "$N_ANTES" ]; then
    decir "Atención: faltan datos de Kuruf. Están en la copia de respaldo, en la carpeta punto config."
fi
decir "Listo, Kuruf ${AHORA%-*} quedó instalado. Tus datos siguen ahí."

# 6. Inicio automático de la sesión MATE
mkdir -p "$(dirname "$AUTO")"
cat > "$AUTO" <<'EOAUTO'
[Desktop Entry]
Type=Application
Name=Kuruf
Exec=/usr/bin/kuruf
Icon=kuruf
NoDisplay=true
X-MATE-Autostart-enabled=true
X-MATE-Autostart-Delay=5
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=5
EOAUTO
anotar "Inicio automático: $AUTO"
decir "Paso 6. Kuruf queda en el inicio de tu sesión: se abre solo cada vez que entras."

# 7. Abrir Kuruf y cómo probarlo
decir "Paso 7. Abro Kuruf."
setsid /usr/bin/kuruf >/dev/null 2>&1 < /dev/null &
for i in $(seq 1 20); do kuruf_corre && break; sleep 1; done
sleep 8
if kuruf_corre; then
    anotar "Kuruf corriendo"
    decir "Kuruf está abierto. Toca dos veces Control derecho y mantenlo. Di: hola."
else
    anotar "Kuruf NO quedó corriendo"
    decir "Kuruf no se quedó abierto. Ábrelo desde el menú, en Acceso universal. Quedó anotado para Claude."
fi
terminar "Terminé."
"""

INSTALAR_KURUF_DESKTOP = """[Desktop Entry]
Type=Application
Name=Instalar Kuruf {v}
Comment=Instala o actualiza Kuruf, el asistente de voz. Habla cada paso y pide la contraseña una vez. No borra tus datos.
Exec=sh -c 'exec bash "$(dirname "$1")/instalar-kuruf.sh"' instalar %k
Icon=system-software-install
Terminal=true
Categories=Accessibility;
"""

LEEME_KURUF_LINUX = """KURUF {v} PARA LINUX (Debian 13 con MATE)
Software libre, GPL 2 o posterior.

QUÉ HAY NUEVO EN {v}
- La tecla para hablar ya funciona en Linux: Control derecho y todas sus combinaciones,
  igual que en Windows (doble toque manteniendo para hablar, un toque para callar,
  F12 consola, F11, R, T, U, M, F9, Bloq Mayús o Insert, Barra espaciadora, Enter,
  Escape y Shift + Q).
- Kuruf habla con la misma voz de Orca (Piper, voz MALE1) y a la misma velocidad.
  Orca no le habla encima; un toque de Control derecho calla a Kuruf.
- Control derecho + M y Control derecho + F9 cambian el micrófono y la salida de
  sonido de todo el sistema.
- El tutorial y la ayuda nombran las teclas de Orca en vez de las de NVDA.
- Lo que todavía no existe en Linux lo dice con la voz: "Esto todavía no está en Linux."

CÓMO INSTALAR
1. Doble clic en "instalar-kuruf.desktop" (Instalar Kuruf). Si Linux pregunta,
   elige "Confiar y ejecutar" o "Ejecutar".
2. Si el doble clic no funciona: aprieta Control + Alt + T, escribe
       bash /media/*/*/instalar-kuruf.sh
   y aprieta Enter.
3. El instalador habla cada paso, pide la contraseña de Debian una sola vez,
   instala lo que falte (necesita internet), cierra el Kuruf viejo, instala o
   actualiza, deja Kuruf en el inicio de la sesión y lo abre.
4. Al final dice cómo probarlo: "Toca dos veces Control derecho y mantenlo. Di: hola."

TUS DATOS
- Tus datos (configuración, agenda, nombre) están en ~/.config/kuruf. Ni el
  instalador ni "apt remove" ni "apt purge" los borran.
- Antes de instalar, el instalador hace una copia en ~/.config/kuruf-respaldo-FECHA.

REGISTRO
- Lo que hizo el instalador: ~/kuruf-instalador.log
- Lo que hace Kuruf: ~/.config/kuruf/asistente.log

ORDEN EN LINUX
Primero Poto 7, después este instalador de Kuruf, reiniciar, y al final Pota 6.
"""


def armar_pendrive_kuruf(deb, salida=SALIDA):
    """0.2.11: los 4 archivos de Kuruf para el pendrive: kuruf_VERSION_amd64.deb,
    instalar-kuruf.sh, instalar-kuruf.desktop y LEEME-Kuruf-Linux.txt (saltos de línea LF)."""
    import shutil

    v = version()
    carpeta = salida / "pendrive-kuruf"
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("kuruf_*_amd64.deb"):
        if viejo.name != f"{PAQUETE}_{v}_amd64.deb":
            print(f"Atención: en {carpeta} queda otro paquete: {viejo.name}")
    shutil.copy2(deb, carpeta / f"{PAQUETE}_{v}_amd64.deb")
    (carpeta / "instalar-kuruf.sh").write_bytes(INSTALAR_KURUF_SH.encode("utf-8"))
    (carpeta / "instalar-kuruf.desktop").write_bytes(INSTALAR_KURUF_DESKTOP.format(v=v).encode("utf-8"))
    (carpeta / "LEEME-Kuruf-Linux.txt").write_bytes(LEEME_KURUF_LINUX.format(v=v).encode("utf-8"))
    return carpeta


if __name__ == "__main__":
    deb = armar()
    print(f"Paquete listo: {deb}")
    print(f"Carpeta para pendrive: {armar_pendrive(deb)}")
    print(f"Carpeta de Kuruf para el pendrive de Panky: {armar_pendrive_kuruf(deb)}")
    sys.exit(0)
