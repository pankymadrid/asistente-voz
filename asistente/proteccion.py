# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.8: que ningún error cierre Kuruf.

- Un error sin capturar (en una ventana, en un hilo o en una orden) se anota en
  asistente.log, se dice un mensaje corto y Kuruf sigue funcionando.
- Si Windows cierra el programa por una falla grave (por ejemplo dentro de una
  biblioteca de audio), faulthandler deja el detalle en fallas.log, junto al
  registro, para poder encontrar la causa.
"""

import faulthandler
import logging
import sys
import threading
import time

log = logging.getLogger(__name__)

AVISO_CADA_SEGUNDOS = 10  # no repetir el aviso si se juntan muchos errores seguidos

# 0.2.9: en Windows, faulthandler también salta con avisos inocentes de COM (por
# ejemplo 0x8001010d, cuando NVDA pregunta por una ventana nueva). Con
# all_threads=True recorría los otros hilos mientras seguían trabajando (el
# autocorrector cargando numpy al abrir la consola) y eso mismo provocaba un
# "access violation" que cerraba Kuruf: la consola quedaba sin responder.
# Revisar solo el hilo de la falla es seguro.
TODOS_LOS_HILOS = sys.platform != "win32"

_avisar = None
_ultimo_aviso = 0.0
_archivo_fallas = None


def _anotar(tipo, valor, rastro, donde):
    global _ultimo_aviso
    try:
        log.error("Error sin capturar (%s)", donde, exc_info=(tipo, valor, rastro))
    except Exception:
        pass
    if _avisar is None or issubclass(tipo, (KeyboardInterrupt, SystemExit)):
        return
    ahora = time.time()
    if ahora - _ultimo_aviso < AVISO_CADA_SEGUNDOS:
        return
    _ultimo_aviso = ahora
    try:
        _avisar()
    except Exception:
        pass


def _gancho(tipo, valor, rastro):
    _anotar(tipo, valor, rastro, "programa")


def _gancho_hilo(args):
    if args.exc_type is SystemExit:
        return
    nombre = args.thread.name if args.thread is not None else "?"
    _anotar(args.exc_type, args.exc_value, args.exc_traceback, f"hilo {nombre}")


def instalar(carpeta=None, avisar=None):
    """Activa la protección. 'avisar' es una función sin argumentos que dice el mensaje
    corto ("Ocurrió un error, pero sigo funcionando")."""
    global _avisar, _archivo_fallas
    _avisar = avisar
    sys.excepthook = _gancho        # wxPython también manda aquí los errores de las ventanas
    threading.excepthook = _gancho_hilo
    if carpeta is not None and _archivo_fallas is None:
        try:
            _archivo_fallas = open(carpeta / "fallas.log", "a", encoding="utf-8")
            _archivo_fallas.write(f"---- {time.strftime('%Y-%m-%d %H:%M:%S')} inicio ----\n")
            _archivo_fallas.flush()
            faulthandler.enable(_archivo_fallas, all_threads=TODOS_LOS_HILOS)
        except Exception:
            log.exception("No se pudo activar faulthandler")


def protegido(funcion, *args, mensaje=None, **kwargs):
    """Llama a 'funcion'; si falla, anota el error y devuelve None sin cerrar nada."""
    try:
        return funcion(*args, **kwargs)
    except Exception:
        _anotar(*sys.exc_info(), mensaje or getattr(funcion, "__name__", "?"))
        return None
