# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Actualizaciones (nuevo en 0.2.8).

- Fuente: las Releases de https://github.com/pankymadrid/asistente-voz, por la API
  pública de GitHub (sin cuenta). Las versiones de prueba (prerelease) solo si se
  marcó "Incluir versiones de prueba".
- Si hay una versión nueva: dice cuál es y un resumen corto de lo que trae, y
  pregunta "¿Actualizo ahora?". Con el sí, descarga dentro del programa (avisa cada
  25 %), revisa que el archivo esté completo y sea auténtico, e instala.
- Auténtico: el tamaño y la suma SHA-256 deben coincidir con SHA256SUMS.txt de la
  Release, y ese archivo debe estar firmado (SHA256SUMS.txt.sig) con la clave de las
  actualizaciones del proyecto, que es distinta de la de los códigos de
  agradecimiento. Decisión segura: sin firma válida, no se instala nada; solo se
  ofrece abrir la página de la Release.
- Windows instalado: el instalador corre en silencio (/VERYSILENT), conserva la
  configuración y los datos (están en %APPDATA%\\Kuruf) y vuelve a abrir Kuruf, que
  avisa "Kuruf se actualizó a la versión X". Si hace falta reiniciar el equipo,
  pregunta antes.
- Portable: descarga el .zip a la carpeta donde está la carpeta de Kuruf, sin
  borrar nada (tampoco la carpeta "datos").
- Linux: descarga el .deb e instala con pkexec (pide la contraseña).
- Búsqueda automática una vez al mes (casilla en la configuración; apagada de
  fábrica: decisión segura). Sin internet, vuelve a intentar al mes siguiente.
"""

import datetime
import hashlib
import json
import logging
import re
import ssl
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

from . import NOMBRE, VERSION, ed25519
from . import configuracion as cfg
from .textos import t

log = logging.getLogger(__name__)

REPOSITORIO = "pankymadrid/asistente-voz"
API = f"https://api.github.com/repos/{REPOSITORIO}/releases"
CLAVE_PUBLICA = bytes.fromhex("9e27969e220a262b3211f13bc8ab7528b113e7db6e6d37394db952f7f1c4749b")
SUMAS = "SHA256SUMS.txt"
DIAS_ENTRE_REVISIONES = 30
TIEMPO_ESPERA = 20
AGENTE = f"{NOMBRE}/{VERSION} (actualizaciones)"


class ErrorActualizacion(Exception):
    """Algo salió mal; el texto se puede decir tal cual."""


# ------------------------------------------------------------------ versiones

def numeros(version):
    """'v0.2.10' -> (0, 2, 10). Lo que no es número se ignora."""
    return tuple(int(n) for n in re.findall(r"\d+", version or "")[:4]) or (0,)


def es_mas_nueva(version, actual=VERSION):
    return numeros(version) > numeros(actual)


def resumen(texto, maximo=240):
    """Resumen corto de la descripción de la Release (sin marcas de Markdown)."""
    lineas = []
    todas = (texto or "").splitlines()
    # Si hay un título "Novedades" (o "What's new"), el resumen empieza ahí: lo útil
    # es lo que trae la versión, no la presentación general de Kuruf.
    for i, linea in enumerate(todas):
        if re.match(r"\s*#+.*(novedades|what.?s new)", linea, re.IGNORECASE):
            todas = todas[i:]
            break
    for linea in todas:
        linea = re.sub(r"[#*_`>\[\]]", "", linea).strip(" -\t")
        linea = re.sub(r"\(https?://[^)]*\)", "", linea)
        if linea:
            lineas.append(linea)
    corto = " ".join(lineas)
    if len(corto) > maximo:
        corto = corto[:maximo].rsplit(" ", 1)[0] + "..."
    return corto


def tipo_de_instalacion():
    """'windows', 'portable', 'linux' o 'codigo' (sin instalar)."""
    if cfg.es_portable():
        return "portable"
    if sys.platform != "win32":
        return "linux" if getattr(sys, "frozen", False) or Path("/usr/share/kuruf").exists() else "codigo"
    return "windows" if getattr(sys, "frozen", False) else "codigo"


def elegir_archivo(assets, tipo):
    """El archivo de la Release que sirve para esta instalación, o None."""
    patrones = {"windows": r"instalador\.exe$", "portable": r"portable\.zip$", "linux": r"\.deb$",
                "codigo": r"instalador\.exe$"}
    for a in assets:
        if re.search(patrones[tipo], a.get("name", ""), re.IGNORECASE):
            return a
    return None


# ------------------------------------------------------------------ internet

def contexto_seguro():
    """Certificados de Windows más los de certifi (va dentro de Kuruf).

    Python no descarga por su cuenta los certificados intermedios que le faltan a
    Windows (Windows sí lo hace), y entonces GitHub fallaba con
    CERTIFICATE_VERIFY_FAILED aunque el navegador funcionara. Se sigue verificando
    siempre: nunca se apaga la revisión del certificado."""
    contexto = ssl.create_default_context()
    try:
        import certifi
        contexto.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError, ssl.SSLError):
        logging.getLogger(__name__).info("Sin certifi: uso solo los certificados de Windows.")
    return contexto


def _abrir(url, aceptar="application/vnd.github+json"):
    pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": aceptar})
    return urllib.request.urlopen(pedido, timeout=TIEMPO_ESPERA, context=contexto_seguro())


def leer_releases(url=API):
    with _abrir(url + "?per_page=20") as r:
        return json.loads(r.read().decode("utf-8"))


def buscar(incluir_prueba=False, releases=None, actual=VERSION):
    """La Release más nueva que la versión actual, o None."""
    releases = leer_releases() if releases is None else releases
    mejor = None
    for rel in releases:
        if rel.get("draft") or (rel.get("prerelease") and not incluir_prueba):
            continue
        version = rel.get("tag_name", "").lstrip("vV")
        if es_mas_nueva(version, actual) and (mejor is None or numeros(version) > numeros(mejor[0])):
            mejor = (version, rel)
    if mejor is None:
        return None
    version, rel = mejor
    return {"version": version, "release": rel, "resumen": resumen(rel.get("body", "")),
            "pagina": rel.get("html_url", f"https://github.com/{REPOSITORIO}/releases")}


def descargar(url, destino, al_avance=None, tamano=None):
    """Descarga a 'destino' avisando cada 25 % con al_avance(porcentaje)."""
    avisado = 0
    with _abrir(url, aceptar="application/octet-stream") as r:
        total = tamano or int(r.headers.get("Content-Length") or 0)
        leido = 0
        with open(destino, "wb") as f:
            for trozo in iter(lambda: r.read(1 << 16), b""):
                f.write(trozo)
                leido += len(trozo)
                if total and al_avance is not None:
                    porcentaje = leido * 100 // total
                    while avisado + 25 <= min(porcentaje, 100) and avisado < 100:
                        avisado += 25
                        if avisado < 100:
                            al_avance(avisado)
    return destino


def suma_sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def leer_sumas(texto):
    """{nombre de archivo: suma} de un SHA256SUMS.txt (formato de sha256sum)."""
    sumas = {}
    for linea in texto.splitlines():
        partes = linea.strip().split()
        if len(partes) == 2 and re.fullmatch(r"[0-9a-fA-F]{64}", partes[0]):
            sumas[partes[1].lstrip("*")] = partes[0].lower()
    return sumas


def verificar(archivo, asset, texto_sumas, firma_hex, publica=CLAVE_PUBLICA):
    """Revisa firma, tamaño y suma. Lanza ErrorActualizacion si algo no calza."""
    try:
        firma = bytes.fromhex(firma_hex.strip())
        firmada = ed25519.verificar(publica, texto_sumas.encode("utf-8"), firma)
    except ValueError:
        firmada = False
    if not firmada:
        raise ErrorActualizacion(t("actualizar.sin_firma"))
    esperada = leer_sumas(texto_sumas).get(asset["name"])
    if not esperada:
        raise ErrorActualizacion(t("actualizar.sin_suma"))
    if Path(archivo).stat().st_size != asset.get("size"):
        raise ErrorActualizacion(t("actualizar.incompleto"))
    if suma_sha256(archivo) != esperada:
        raise ErrorActualizacion(t("actualizar.suma_mala"))
    return True


def _texto_asset(assets, nombre):
    for a in assets:
        if a.get("name") == nombre:
            with _abrir(a["browser_download_url"], aceptar="application/octet-stream") as r:
                return r.read().decode("utf-8", errors="replace")
    return None


# ------------------------------------------------------------------ instalar

def instalar_windows(instalador):
    """Corre el instalador en silencio un momento después de que Kuruf se cierre.
    /REABRIR hace que el instalador vuelva a abrir Kuruf al terminar."""
    comando = (f"Start-Sleep -Seconds 3; Start-Process -FilePath '{instalador}' "
               f"-ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/REABRIR=1'")
    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", comando],
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | 0x00000008)  # DETACHED


def instalar_linux(paquete):
    r = subprocess.run(["pkexec", "apt-get", "install", "-y", str(paquete)], timeout=900)
    if r.returncode != 0:
        raise ErrorActualizacion(t("actualizar.linux_fallo"))


# ------------------------------------------------------------------ con el núcleo

def toca_revisar(config, ahora=None):
    """True si la búsqueda automática está activada y pasó un mes desde la última."""
    if not config.get("actualizaciones", "automaticas"):
        return False
    ahora = ahora or datetime.datetime.now()
    try:
        ultima = datetime.datetime.fromisoformat(config.get("actualizaciones", "ultima_revision"))
    except ValueError:
        return True
    return (ahora - ultima).days >= DIAS_ENTRE_REVISIONES


def _anotar_revision(config):
    config.set("actualizaciones", "ultima_revision", datetime.datetime.now().isoformat(timespec="seconds"))
    try:
        config.guardar()
    except OSError:
        log.exception("No se pudo guardar la fecha de revisión")


def buscar_y_ofrecer(nucleo, manual=False, al_terminar=None):
    """Busca en segundo plano; si hay versión nueva, pregunta "¿Actualizo ahora?"."""
    def trabajar():
        config = nucleo.config
        try:
            nueva = buscar(config.get("actualizaciones", "prueba"))
            _anotar_revision(config)
        except Exception as e:
            log.warning("No se pudo buscar actualizaciones: %s", e)
            if manual:
                nucleo.enviar("sonido_y_decir", ("sin_internet", t("actualizar.sin_conexion")))
            else:
                _anotar_revision(config)  # automática: se intenta de nuevo el mes siguiente
            return
        finally:
            if al_terminar is not None:
                al_terminar()
        if nueva is None:
            if manual:
                nucleo.enviar("decir", t("actualizar.al_dia", version=VERSION))
            return
        if nueva["version"] == config.get("actualizaciones", "aviso_version") and not manual:
            return  # ya se ofreció esta versión y se dijo que no: no insistir cada mes
        config.set("actualizaciones", "aviso_version", nueva["version"])
        frase = t("actualizar.hay_nueva", version=nueva["version"], resumen=nueva["resumen"] or "")
        nucleo.enviar("preguntar", (frase, lambda: actualizar(nucleo, nueva)))

    threading.Thread(target=trabajar, daemon=True, name="actualizaciones").start()


def actualizar(nucleo, nueva):
    """Descarga, revisa e instala (en segundo plano)."""
    def trabajar():
        try:
            _actualizar(nucleo, nueva)
        except ErrorActualizacion as e:
            nucleo.enviar("sonido_y_decir", ("error", str(e)))
        except Exception:
            log.exception("Error al actualizar")
            nucleo.enviar("sonido_y_decir", ("error", t("actualizar.error")))

    threading.Thread(target=trabajar, daemon=True, name="actualizar").start()


def _actualizar(nucleo, nueva):
    tipo = tipo_de_instalacion()
    if tipo == "codigo":
        raise ErrorActualizacion(t("actualizar.desde_codigo", pagina=nueva["pagina"]))
    assets = nueva["release"].get("assets", [])
    asset = elegir_archivo(assets, tipo)
    if asset is None:
        raise ErrorActualizacion(t("actualizar.sin_archivo"))
    texto_sumas = _texto_asset(assets, SUMAS)
    firma = _texto_asset(assets, SUMAS + ".sig")
    if not texto_sumas or not firma:
        raise ErrorActualizacion(t("actualizar.sin_firma"))
    if tipo == "portable":
        destino = cfg.PROYECTO.parent / asset["name"]
    else:
        destino = Path(tempfile.mkdtemp(prefix="kuruf-actualizacion-")) / asset["name"]
    nucleo.enviar("decir", t("actualizar.descargando", version=nueva["version"]))
    descargar(asset["browser_download_url"], destino,
              al_avance=lambda p: nucleo.enviar("decir", t("actualizar.avance", porcentaje=p)),
              tamano=asset.get("size"))
    verificar(destino, asset, texto_sumas, firma)
    log.info("Actualización %s descargada y revisada: %s", nueva["version"], destino)
    if tipo == "portable":
        nucleo.enviar("decir", t("actualizar.portable_listo", archivo=destino.name, carpeta=str(destino.parent)))
        return
    if tipo == "linux":
        nucleo.enviar("decir", t("actualizar.linux_clave"))
        instalar_linux(destino)
        nucleo.enviar("decir", t("actualizar.linux_listo", version=nueva["version"]))
        return
    nucleo.enviar("decir", t("actualizar.instalando"))
    instalar_windows(destino)
    nucleo.enviar("salir_para_actualizar", None)


def al_iniciar_actualizado(nucleo):
    """Kuruf.exe --actualizado: lo abre el instalador después de actualizar."""
    nucleo.enviar("decir", t("actualizar.listo", version=VERSION))
    marca = cfg.carpeta_datos() / "reiniciar-equipo.txt"
    if marca.exists():
        try:
            marca.unlink()
        except OSError:
            pass
        nucleo.enviar("preguntar", (t("actualizar.reiniciar"), reiniciar_equipo))


def reiniciar_equipo():
    if sys.platform == "win32":
        subprocess.Popen(["shutdown", "/r", "/t", "30"])
    else:
        subprocess.Popen(["systemctl", "reboot"])
