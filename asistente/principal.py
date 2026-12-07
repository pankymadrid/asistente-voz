# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arranque del asistente.

  pythonw iniciar.pyw              modo normal: segundo plano, sin consola.
  python -m asistente --texto      modo texto: se escriben las órdenes (para probar).
  python -m asistente --texto --mostrar   además muestra en pantalla lo que dice.
"""

import argparse
import ctypes
import logging
import logging.handlers
import sys

from . import NOMBRE, VERSION, inicio_automatico
from .configuracion import Configuracion, carpeta_datos
from .entender import Entendedor
from .escuchar import Oido
from .nucleo import Nucleo
from .sonidos import Sonidos
from .voz import Voz

log = logging.getLogger("asistente")

NOMBRE_MUTEX = "Local\\AsistenteVozAccesible"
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


def ya_esta_abierto():
    """Evita abrir dos copias del asistente a la vez."""
    if sys.platform != "win32":
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    ya_esta_abierto.mutex = kernel32.CreateMutexW(None, False, NOMBRE_MUTEX)
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


class VozVisible(Voz):
    """Voz que además escribe en pantalla lo que dice (modo --mostrar)."""

    def decir(self, texto, recordar=True):
        print(f"ASISTENTE: {texto}", flush=True)
        super().decir(texto, recordar)


def modo_texto(nucleo):
    nucleo.decir("Asistente listo, modo texto. Escribe una orden y aprieta Enter.")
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
    p.add_argument("--verificar-codigo", metavar="CODIGO",
                   help="revisa un código de agradecimiento (lo usa el instalador): "
                        "termina con 0 si es válido y 2 si no")
    args = p.parse_args(argv)

    if args.verificar_codigo is not None:
        from .donaciones import leer_codigo

        sys.exit(0 if leer_codigo(args.verificar_codigo) else 2)

    preparar_registro()
    log.info("---- inicio %s %s ----", NOMBRE, VERSION)
    config = Configuracion()
    voz = (VozVisible if args.mostrar else Voz)(config)

    if not args.texto and ya_esta_abierto():
        voz.decir("El asistente ya está abierto.")
        voz.esperar(3)
        return

    sonidos = Sonidos(config)
    sonidos.preparar()
    entendedor = Entendedor(nombres_usuario=config.nombres)
    nucleo = Nucleo(config, voz, sonidos, Oido(), entendedor, simular=args.simular)

    if args.texto:
        modo_texto(nucleo)
    else:
        try:
            if config.get("general", "iniciar_al_encender"):
                inicio_automatico.aplicar(True)  # deja la ruta al día
        except OSError:
            log.exception("No se pudo revisar el inicio automático")
        from .bandeja import AppAsistente

        AppAsistente(nucleo).MainLoop()
    log.info("---- fin ----")
