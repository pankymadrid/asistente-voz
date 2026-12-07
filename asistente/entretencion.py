# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Saludo, despedidas, chistes, manifiesto, recetas y "canta una canción"
(version-0.2.3.md, "Agregado por Panky el 7 de diciembre, 1:43").

Los textos están en archivos que se pueden editar con el Bloc de notas:
  - chistes.ini     chistes normales y chistes negros (escondidos)
  - manifiesto.txt  el manifiesto (por ahora, un texto provisorio)
  - recetas.ini     recetas chilenas
Los audios del canto están en sonidos/canto (canto-3.wav y canto-4.wav).
"""

import configparser
import datetime
import logging
import random

from .configuracion import PROYECTO

log = logging.getLogger(__name__)

CHISTES = PROYECTO / "chistes.ini"
MANIFIESTO = PROYECTO / "manifiesto.txt"
RECETAS = PROYECTO / "recetas.ini"
CARPETA_CANTO = PROYECTO / "sonidos" / "canto"

DESPEDIDAS = [
    "A mimir.",
    "Buenas noches, los pastores.",
    "Chau chau.",
    "Y chao, los vimos.",
    "Sayonara.",
    "Ni hao.",
    "Hasta la vista, baby.",
    "Nos olemos.",
    "Nos vemos, muajajaja.",
    "Palestina libre.",
]

MENCION_MUSICA = ("Si quieres escuchar música, puedo abrir tu carpeta de música con el reproductor "
                  "del sistema: di abre música.")
CANTO = [
    "Uy, no soy muy bueno cantando. Mejor no insistas.",
    "Ya, no insistas más, por favor.",
    "Bueno, ya que insistes. Ahí va.",
    "Ya, esta es la última. Ahí va.",
    "No me sé más canciones. Si insistes, empezamos de nuevo.",
]
AUDIO_CANTO = {2: "canto-3.wav", 3: "canto-4.wav"}  # vez del ciclo (desde 0) -> archivo


def saludo_segun_hora(ahora=None):
    hora = (ahora or datetime.datetime.now()).hour
    if 5 <= hora < 12:
        return "Buenos días"
    if 12 <= hora < 20:
        return "Buenas tardes"
    return "Buenas noches"


def despedida(azar=random):
    return azar.choice(DESPEDIDAS)


def _leer_ini(ruta):
    cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cp.optionxform = str
    try:
        cp.read(ruta, encoding="utf-8-sig")
    except configparser.Error:
        log.exception("%s tiene un error", ruta.name)
    return cp


def leer_chistes(ruta=CHISTES):
    """{'normales': [...], 'negros': [...]} desde chistes.ini."""
    cp = _leer_ini(ruta)
    chistes = {"normales": [], "negros": []}
    for seccion in cp.sections():
        tipo = "negros" if seccion.lower().startswith("negro") else "normales"
        texto = cp[seccion].get("texto", "").strip()
        if texto and not cp[seccion].get("desactivado", "no").strip().lower() in ("si", "sí"):
            chistes[tipo].append(texto)
    return chistes


def leer_recetas(ruta=RECETAS):
    """Lista de recetas: dict con nombre, porciones, ingredientes (lista) y pasos (lista)."""
    cp = _leer_ini(ruta)
    recetas = []
    for seccion in cp.sections():
        s = cp[seccion]
        recetas.append({
            "nombre": s.get("nombre", seccion).strip(),
            "presentacion": s.get("presentacion", "").strip(),
            "porciones": s.get("porciones", "").strip(),
            "ingredientes": [x.strip() for x in s.get("ingredientes", "").split("|") if x.strip()],
            "pasos": [x.strip() for x in s.get("pasos", "").split("|") if x.strip()],
        })
    return [r for r in recetas if r["ingredientes"] or r["pasos"]]


def leer_manifiesto(ruta=MANIFIESTO):
    try:
        texto = ruta.read_text(encoding="utf-8-sig")
    except OSError:
        return "El manifiesto todavía no está listo."
    lineas = [x.strip() for x in texto.splitlines() if x.strip() and not x.lstrip().startswith("#")]
    return " ".join(lineas) or "El manifiesto todavía no está listo."


class Entretencion:
    """Lo que el asistente recuerda durante la sesión: qué chistes contó, en qué
    receta y paso va, y cuántas veces le pidieron cantar."""

    def __init__(self):
        self.chiste_normal = 0
        self.chiste_negro = 0
        self.receta = -1
        self.paso = -1
        self.veces_canto = 0

    # ---------------------------------------------------------- chistes
    def chiste(self, negro=False):
        chistes = leer_chistes()
        if negro:
            lista, indice = chistes["negros"], self.chiste_negro
        else:
            lista, indice = chistes["normales"], self.chiste_normal
        if indice >= len(lista):
            if negro:
                return "No me sé más chistes de ese tipo."
            return ("No me sé ningún chiste más. Cuando tenga conexión con una inteligencia artificial, "
                    "podré buscar otros en internet.")
        if negro:
            self.chiste_negro += 1
        else:
            self.chiste_normal += 1
        return lista[indice]

    # ---------------------------------------------------------- recetas
    def receta_nueva(self):
        recetas = leer_recetas()
        if self.receta + 1 >= len(recetas):
            return ("No me sé más recetas. Cuando tenga conexión con una inteligencia artificial, "
                    "podré buscar otras en internet.")
        self.receta += 1
        self.paso = -1
        r = recetas[self.receta]
        texto = f"{r['nombre']}."
        if r["presentacion"]:
            texto += f" {r['presentacion']}"
        if r["porciones"]:
            texto += f" Para {r['porciones']}."
        return texto + " Di: léeme los ingredientes, o siguiente paso. Para otra, di: otra receta."

    def _receta_actual(self):
        recetas = leer_recetas()
        if not (0 <= self.receta < len(recetas)):
            return None
        return recetas[self.receta]

    def ingredientes(self):
        r = self._receta_actual()
        if r is None:
            return "Primero pídeme una receta: di dame una receta."
        return f"Ingredientes de {r['nombre']}: " + "; ".join(r["ingredientes"]) + "."

    def siguiente_paso(self):
        r = self._receta_actual()
        if r is None:
            return "Primero pídeme una receta: di dame una receta."
        if self.paso + 1 >= len(r["pasos"]):
            return f"Ya no quedan pasos. {r['nombre']} está lista. ¡Buen provecho!"
        self.paso += 1
        ultimo = " Es el último paso." if self.paso == len(r["pasos"]) - 1 else ""
        return f"Paso {self.paso + 1}: {r['pasos'][self.paso]}{ultimo}"

    def repetir_paso(self):
        r = self._receta_actual()
        if r is None or self.paso < 0:
            return self.siguiente_paso()
        return f"Paso {self.paso + 1}: {r['pasos'][self.paso]}"

    # ---------------------------------------------------------- cantar
    def cantar(self):
        """(frase, archivo de audio o None). Avanza el ciclo."""
        vez = self.veces_canto
        self.veces_canto = (vez + 1) % len(CANTO)
        frase = CANTO[vez]
        if vez == 0:
            frase += " " + MENCION_MUSICA
        archivo = AUDIO_CANTO.get(vez)
        return frase, (CARPETA_CANTO / archivo) if archivo else None
