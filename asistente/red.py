# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.9: conexiones seguras para todo Kuruf.

Todas las conexiones (Wikipedia, diccionario, clima, monedas, noticias, radios,
podcasts, farmacias, actualizaciones) usan los certificados de Windows más los
de certifi (va dentro de Kuruf). Python no descarga por su cuenta los
certificados intermedios que le faltan a Windows (Windows sí lo hace), y en
algunos equipos fallaba con CERTIFICATE_VERIFY_FAILED aunque el navegador
funcionara. Se verifica siempre: nunca se apaga la revisión del certificado.
"""

import logging
import ssl
import threading
import urllib.request

log = logging.getLogger(__name__)

_contexto = None
_candado = threading.Lock()


def crear_contexto():
    """Contexto nuevo: certificados de Windows (o del sistema) más los de certifi."""
    contexto = ssl.create_default_context()
    try:
        import certifi

        contexto.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError, ssl.SSLError):
        log.info("Sin certifi: uso solo los certificados del sistema.")
    # Siempre revisando el certificado y el nombre del sitio.
    contexto.check_hostname = True
    contexto.verify_mode = ssl.CERT_REQUIRED
    return contexto


def contexto_seguro():
    """El contexto compartido (se arma una sola vez: cargar certificados tarda)."""
    global _contexto
    with _candado:
        if _contexto is None:
            _contexto = crear_contexto()
        return _contexto


def abrir(pedido, timeout):
    """urllib.request.urlopen con el contexto seguro."""
    return urllib.request.urlopen(pedido, timeout=timeout, context=contexto_seguro())


def instalar():
    """Que cualquier otra conexión con urllib (también de bibliotecas) use el mismo
    contexto seguro. Se llama al iniciar Kuruf."""
    try:
        manejador = urllib.request.HTTPSHandler(context=contexto_seguro())
        urllib.request.install_opener(urllib.request.build_opener(manejador))
    except Exception:
        log.exception("No se pudo preparar las conexiones seguras")
