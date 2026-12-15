# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arranque del asistente.

  pythonw iniciar.pyw              modo normal: segundo plano, sin consola.
  python -m asistente --texto      modo texto: se escriben las órdenes (para probar).
  python -m asistente --texto --mostrar   además muestra en pantalla lo que dice.
  Kuruf.exe --tutorial             abre el tutorial al iniciar (lo usa el instalador).
  python -m asistente --texto --idioma en  modo texto en inglés (para probar).
"""

import argparse
import ctypes
import logging
import logging.handlers
import sys

from . import NOMBRE, VERSION, inicio_automatico, textos
from . import configuracion as cfg
from .configuracion import Configuracion, carpeta_datos
from .entender import Entendedor
from .escuchar import Oido
from .nucleo import Nucleo
from .sonidos import Sonidos
from .voz import Voz

log = logging.getLogger("asistente")

NOMBRE_MUTEX = "Local\\Kuruf"
PALABRAS_CONFIRMAR = {"ok", "si", "sí", "confirmar", "enter"}
PALABRAS_CANCELAR = {"cancelar", "escape", "no"}


def preparar_registro():
    carpeta = carpeta_datos()
    carpeta.mkdir(parents=True, exist_ok=True)
    manejador = logging.handlers.RotatingFileHandler(
        carpeta / "asistente.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    manejador.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s"))
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    raiz.addHandler(manejador)


def leer_idioma_instalador(config):
    """El instalador deja idioma.txt ("es" o "en"): se pasa a config.ini y se borra
    (igual que instalacion.txt)."""
    archivo = carpeta_datos() / "idioma.txt"
    try:
        idioma = archivo.read_text(encoding="utf-8-sig").strip().lower()
    except OSError:
        return None
    if idioma in cfg.IDIOMAS:
        config.set("general", "idioma", idioma)
        config.guardar()
    else:
        idioma = None
    try:
        archivo.unlink()
    except OSError:
        log.warning("No se pudo borrar %s", archivo)
    return idioma


def aplicar_diseno_028(config):
    """0.2.8: el diseño oscuro y grande (para baja visión) pasa a ser el de fábrica. Quien
    tenía "los colores de Windows" (lo de fábrica antes) pasa una sola vez al nuevo; quien
    eligió otro a mano lo conserva."""
    from . import colores

    try:
        if not config.get("general", "diseno_028"):
            if config.get("general", "colores") == "sistema":
                config.set("general", "colores", "kuruf")
                log.info("Colores: paso al diseño Kuruf para baja visión (0.2.8)")
            config.set("general", "diseno_028", True)
            if config.archivo.exists():
                config.guardar()
        colores.configurar(config)
    except Exception:
        log.exception("No se pudo aplicar el diseño de 0.2.8")


def ya_esta_abierto():
    """Evita abrir dos copias del asistente a la vez."""
    if sys.platform != "win32":
        return _ya_esta_abierto_linux()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    ya_esta_abierto.mutex = kernel32.CreateMutexW(None, False, NOMBRE_MUTEX)
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def _ya_esta_abierto_linux():
    """0.2.11: en Linux, un candado de archivo (se suelta solo si Kuruf se cierra o se cae).
    Así el inicio automático y el instalador no abren dos Kuruf a la vez."""
    import fcntl
    import os
    import tempfile
    from pathlib import Path

    carpeta = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    try:
        archivo = open(Path(carpeta) / f"kuruf-{os.getuid()}.lock", "w")
    except OSError:
        return False
    try:
        fcntl.flock(archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        archivo.close()
        return True
    _ya_esta_abierto_linux.archivo = archivo  # mientras exista, el candado sigue puesto
    return False


class VozVisible(Voz):
    """Voz que además escribe en pantalla lo que dice (modo --mostrar)."""

    def decir(self, texto, recordar=True):
        print(f"KURUF: {texto}", flush=True)
        super().decir(texto, recordar)


def modo_texto(nucleo):
    nucleo.decir(textos.t("principal.modo_texto"))
    nucleo.al_salir = lambda: None
    if sys.stdin is not None and not sys.stdin.isatty():
        # Órdenes desde un archivo: se leen en UTF-8 (con o sin BOM), no en la codificación antigua de Windows.
        try:
            sys.stdin.reconfigure(encoding="utf-8-sig", errors="replace")
        except (AttributeError, ValueError):
            pass
    if not nucleo.acciones.simular:  # avisos de la agenda también en el modo texto
        import threading

        threading.Thread(target=nucleo._vigilar_agenda, daemon=True, name="agenda").start()
    while not nucleo.terminado.is_set():
        try:
            linea = input()
        except (EOFError, KeyboardInterrupt):
            break
        nucleo.procesar_escrito(linea)  # "sí" y "no" responden la pregunta; lo demás es una orden
    nucleo.voz.esperar(3)


def main(argv=None):
    p = argparse.ArgumentParser(prog="asistente", description=f"{NOMBRE} {VERSION}")
    p.add_argument("--texto", action="store_true", help="escribir órdenes en vez de hablar")
    p.add_argument("--mostrar", action="store_true", help="mostrar en pantalla lo que dice")
    p.add_argument("--simular", action="store_true", help="no abrir ni escribir nada de verdad")
    p.add_argument("--tutorial", action="store_true", help="abrir el tutorial al iniciar")
    p.add_argument("--actualizado", action="store_true",
                   help="lo usa el instalador al terminar una actualización (0.2.8)")
    p.add_argument("--idioma", choices=sorted(cfg.IDIOMAS), help="idioma solo por esta vez (es o en)")
    p.add_argument("--verificar-codigo", metavar="CODIGO",
                   help="revisa un código de agradecimiento (lo usa el instalador): "
                        "termina con 0 si es válido y 2 si no")
    args = p.parse_args(argv)

    if args.verificar_codigo is not None:
        from .donaciones import leer_codigo

        sys.exit(0 if leer_codigo(args.verificar_codigo) else 2)

    migrados = None
    try:
        migrados = cfg.migrar_datos_viejos()  # 0.2.5: de %APPDATA%\\AsistenteVoz a %APPDATA%\\Kuruf
    except OSError:
        pass  # se anota en el registro más abajo, cuando ya existe
    preparar_registro()
    log.info("---- inicio %s %s ----", NOMBRE, VERSION)
    if migrados is not None:
        log.info("Copiados %s archivos desde %s (no se borró)", migrados, cfg.carpeta_datos_vieja())
    config = Configuracion()
    primera_vez_portable = cfg.es_portable() and not config.archivo.exists()
    leer_idioma_instalador(config)
    idioma = args.idioma or config.get("general", "idioma")
    textos.usar(idioma)
    log.info("Idioma: %s. Portable: %s. Datos en %s", idioma, cfg.es_portable(), carpeta_datos())
    aplicar_diseno_028(config)
    voz = (VozVisible if args.mostrar else Voz)(config)

    if not args.texto and ya_esta_abierto():
        voz.decir(textos.t("principal.ya_abierto"))
        voz.esperar(3)
        return

    sonidos = Sonidos(config)
    try:
        sonidos.preparar()
    except Exception:
        log.exception("No se pudieron preparar los sonidos")
    entendedor = Entendedor(cfg.ordenes_para(idioma), nombres_usuario=config.nombres)
    nucleo = Nucleo(config, voz, sonidos, Oido(cfg.modelo_para(idioma)), entendedor, simular=args.simular)
    # 0.2.8: ningún error cierra Kuruf; se anota, se dice un aviso corto y sigue.
    from . import proteccion

    proteccion.instalar(carpeta_datos(), avisar=lambda: nucleo.enviar("decir", textos.t("nucleo.error_seguir")))

    if args.texto:
        modo_texto(nucleo)
    else:
        try:
            # En la versión portable no se toca el registro del computador prestado.
            if not cfg.es_portable():
                inicio_automatico.quitar_viejo()  # 0.2.5: sin la entrada vieja AsistenteVozAccesible
                if config.get("general", "iniciar_al_encender"):
                    inicio_automatico.aplicar(True)  # deja la ruta al día
                elif sys.platform != "win32" and inicio_automatico.esta_activo():
                    # 0.2.11: el instalador de Linux dejó Kuruf en el inicio de la sesión: la
                    # configuración lo muestra marcado, para que no se quite sin querer.
                    config.set("general", "iniciar_al_encender", True)
                    config.guardar()
        except OSError:
            log.exception("No se pudo revisar el inicio automático")
        from .bandeja import AppAsistente

        app = AppAsistente(nucleo, tutorial=args.tutorial, primera_vez_portable=primera_vez_portable)
        if args.actualizado:
            from . import actualizaciones

            actualizaciones.al_iniciar_actualizado(nucleo)
        app.MainLoop()
    log.info("---- fin ----")
