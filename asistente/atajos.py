# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Atajos de teclado con la tecla del asistente (Control derecho por defecto).

Por defecto (version-0.2.3.md):
  - Control derecho + F11: lee el nombre de la ventana que está al frente.
  - Control derecho + F12: abre la consola para escribir órdenes.
  - Control derecho + Insert: abre la configuración. Si NVDA (u Orca) usa
    Insert como tecla modificadora y no Bloq Mayús, pasa a ser
    Control derecho + Bloq Mayús.
  - Control derecho + R: lee recomendaciones y órdenes (otra vez R lee más).
  - Control derecho + Escape: si hay una pregunta o un dictado esperando, lo
    cancela; si no, abre la ventana para cerrar el asistente ("¿Seguro?").
  - Control derecho + T: abre el tutorial (nuevo en 0.2.4).
  - Control derecho + U: qué fue lo último que hice (nuevo en 0.2.8).
  - Control derecho + L: leer lo último que se dictó, solo sin lector de pantalla
    (con NVDA se usan sus propios atajos; nuevo en 0.2.8).
  - Control derecho + flecha abajo, solo dentro de la consola: otras
    sugerencias del autocorrector (nuevo en 0.2.8).
  - Control derecho + M: el siguiente micrófono; con Shift, el anterior (0.2.9).
  - Control derecho + F9: la siguiente salida de sonido; con Shift, la anterior
    (0.2.9). No se usa la S: en muchos programas Control + S es guardar.
  - Control derecho + Barra espaciadora: dictar en la casilla de texto con foco,
    mientras se mantiene apretado (nuevo en 0.2.6). Control + Espacio se usa en
    algunos programas (autocompletar en editores, cambio de idioma del teclado
    en chino o japonés, ibus o fcitx en Linux), pero casi siempre con el Control
    izquierdo, que sigue funcionando igual. Si choca, se cambia en Atajos.
Todos se cambian en la configuración. Solo se toma el Control derecho: con el
Control izquierdo, las teclas siguen haciendo lo de siempre en cada programa.
"""

import json
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger(__name__)

# Nombre guardado -> (texto para la persona, código de tecla de Windows).
TECLAS = {
    "desactivado": ("Desactivado", None),
    **{f"f{n}": (f"F{n}", 0x6F + n) for n in range(1, 13)},
    "insert": ("Insert", 0x2D),
    "bloq_mayus": ("Bloq Mayús", 0x14),
    "escape": ("Escape", 0x1B),
    "inicio": ("Inicio", 0x24),
    "fin": ("Fin", 0x23),
    "retroceso": ("Retroceso", 0x08),
    "pausa": ("Pausa", 0x13),
    "espacio": ("Barra espaciadora", 0x20),
    # 0.2.8: flechas (para atajos que solo funcionan dentro de la consola).
    "flecha_abajo": ("Flecha abajo", 0x28),
    "flecha_arriba": ("Flecha arriba", 0x26),
    # Letras, menos la Q (Control derecho + Shift + Q cierra el asistente).
    **{c.lower(): (c, ord(c)) for c in "ABCDEFGHIJKLMNOPRSTUVWXYZ"},
}

# Atajo -> (descripción, tecla por defecto). "auto": según la tecla de NVDA u Orca.
ATAJOS = {
    "titulo": ("Leer el nombre de la ventana", "f11"),
    "consola": ("Abrir la consola para escribir órdenes", "f12"),
    "configuracion": ("Abrir la configuración", "auto"),
    "recomendaciones": ("Leer recomendaciones y órdenes", "r"),
    "cerrar": ("Cerrar el asistente (pregunta antes; si hay algo esperando, lo cancela)", "escape"),
    # Nuevo en 0.2.4.
    "tutorial": ("Abrir el tutorial", "t"),
    # Nuevo en 0.2.6: se mantiene apretado mientras se dicta.
    "dictar": ("Dictar en la casilla de texto (mantener apretado mientras hablas)", "espacio"),
    # Nuevo en 0.2.8.
    "ultimo": ("Decir qué fue lo último que hice (otra vez: lo anterior)", "u"),
    "leer_dictado": ("Leer lo último que dictaste (solo si no hay lector de pantalla)", "l"),
    "sugerencias": ("En la consola: otras sugerencias para la palabra", "flecha_abajo"),
    # Nuevo en 0.2.9: con Shift, al anterior.
    "microfono": ("Cambiar al siguiente micrófono (con Shift: al anterior)", "m"),
    "salida": ("Cambiar a la siguiente salida de sonido (con Shift: a la anterior)", "f9"),
}
# 0.2.9: atajos que también funcionan con Shift (van al anterior: 'atajo_<nombre>_anterior').
CON_SHIFT = {"microfono", "salida"}
# Atajos que solo funcionan dentro de la consola (no se toman en todo Windows).
SOLO_CONSOLA = {"sugerencias"}
OPCIONES = {"auto": "Automática: Insert, o Bloq Mayús si NVDA usa Insert",
            **{k: v[0] for k, v in TECLAS.items()}}

# Opciones de NVDA (config/configFlags.py, NVDAKey): qué teclas son la "tecla de NVDA".
NVDA_BLOQ_MAYUS, NVDA_INSERT_NUMERICO, NVDA_INSERT = 1, 2, 4


def teclas_nvda(archivo=None):
    """Teclas modificadoras de NVDA (o de Orca en Linux): conjunto con
    'bloq_mayus' y/o 'insert'. Si no se puede saber, lo de fábrica: {'insert'}."""
    if sys.platform != "win32":
        return _teclas_orca()
    archivo = Path(archivo) if archivo else Path(os.environ.get("APPDATA", "")) / "nvda" / "nvda.ini"
    teclado = _seccion_configobj(archivo, "keyboard")
    if teclado is None:
        return {"insert"}
    teclas = set()
    valor = teclado.get("NVDAModifierKeys")
    if valor is not None:
        try:
            n = int(valor)
        except ValueError:
            return {"insert"}
        if n & NVDA_BLOQ_MAYUS:
            teclas.add("bloq_mayus")
        if n & (NVDA_INSERT | NVDA_INSERT_NUMERICO):
            teclas.add("insert")
        return teclas or {"insert"}
    # Versiones antiguas de NVDA: una opción por tecla.
    si = ("true", "1", "yes")
    if teclado.get("useCapsLockAsNVDAModifierKey", "False").strip().lower() in si:
        teclas.add("bloq_mayus")
    if (teclado.get("useNumpadInsertAsNVDAModifierKey", "True").strip().lower() in si or
            teclado.get("useExtendedInsertAsNVDAModifierKey", "True").strip().lower() in si):
        teclas.add("insert")
    return teclas or {"insert"}


def _seccion_configobj(archivo, nombre):
    """Lee una sección de primer nivel de un archivo de NVDA (formato configobj, que
    tiene subsecciones [[...]] que configparser no entiende). {clave: valor} o None."""
    try:
        lineas = Path(archivo).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return None
    valores, dentro = None, False
    for linea in lineas:
        limpia = linea.strip()
        if limpia.startswith("[["):  # subsección: sus claves no son de la sección
            dentro = False
            continue
        if limpia.startswith("["):
            dentro = limpia == f"[{nombre}]"
            if dentro:
                valores = {}
            continue
        if dentro and "=" in limpia and not limpia.startswith("#"):
            clave, valor = limpia.split("=", 1)
            valores.setdefault(clave.strip(), valor.strip().strip('"'))
    return valores


def _teclas_orca():
    """Orca: ~/.local/share/orca/user-settings.conf, opción orcaModifierKeys (sin probar)."""
    archivo = Path.home() / ".local" / "share" / "orca" / "user-settings.conf"
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        nombres = datos.get("general", {}).get("orcaModifierKeys", [])
    except (OSError, ValueError, AttributeError):
        return {"insert"}
    teclas = set()
    if "Caps_Lock" in nombres:
        teclas.add("bloq_mayus")
    if "Insert" in nombres or "KP_Insert" in nombres:
        teclas.add("insert")
    return teclas or {"insert"}


def tecla_configuracion_automatica(teclas_lector=None):
    """Insert, salvo que el lector use Insert y no Bloq Mayús: entonces Bloq Mayús."""
    teclas = teclas_lector if teclas_lector is not None else teclas_nvda()
    if "bloq_mayus" in teclas:
        return "insert"
    if "insert" in teclas:
        return "bloq_mayus"
    return "insert"


def tecla_de(config, atajo, teclas_lector=None):
    """Nombre guardado de la tecla de un atajo, ya resuelto ("auto" -> insert o bloq_mayus)."""
    valor = config.get("atajos", atajo)
    if valor == "auto":
        return tecla_configuracion_automatica(teclas_lector)
    return valor


def mapa(config, teclas_lector=None):
    """{código de tecla: acción} para el Detector. Acción: 'atajo_<nombre>'."""
    resultado = {}
    for atajo in ATAJOS:
        if atajo in SOLO_CONSOLA:
            continue
        _, vk = TECLAS.get(tecla_de(config, atajo, teclas_lector), (None, None))
        if vk is not None and vk not in resultado:
            resultado[vk] = f"atajo_{atajo}"
    return resultado


def descripcion(atajo):
    """Descripción del atajo en el idioma elegido."""
    from .textos import t

    return t(f"atajo.{atajo}", ATAJOS[atajo][0])


def nombre_tecla(tecla):
    """Nombre de una tecla en el idioma elegido: 'F11', 'Barra espaciadora' o 'Space bar'."""
    from .textos import t

    return t(f"tecla.{tecla}", TECLAS[tecla][0])


def combinacion(config, atajo, nombre_tecla_asistente="Control derecho", teclas_lector=None):
    """'Control derecho más T' según lo configurado, o None si el atajo está desactivado."""
    from .textos import t

    tecla = tecla_de(config, atajo, teclas_lector)
    if tecla == "desactivado" or tecla not in TECLAS:
        return None
    return t("atajo.combinacion", tecla=nombre_tecla_asistente, otra=nombre_tecla(tecla))


def describir(config, nombre_tecla_asistente="Control derecho", teclas_lector=None):
    """Frases como 'Control derecho más F11: leer el nombre de la ventana'."""
    partes = []
    for atajo in ATAJOS:
        teclas = combinacion(config, atajo, nombre_tecla_asistente, teclas_lector)
        if teclas:
            d = descripcion(atajo)
            partes.append(f"{teclas}: {d[0].lower()}{d[1:]}")
    return partes
