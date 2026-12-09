# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Conceptos con Wikipedia (nuevo en 0.2.6).

"qué es la fotosíntesis", "quién fue Violeta Parra", "explícame la Revolución
Francesa". Para palabras sueltas se sigue usando el diccionario (Wikcionario);
para conceptos se lee el resumen corto de Wikipedia en español (en inglés, la
Wikipedia en inglés), con su API pública. Siempre se nombra la fuente:
"Según Wikipedia...". Los textos de Wikipedia tienen licencia CC BY-SA.

Después se puede decir "lee más" (sigue leyendo el artículo) o "abre en el
navegador". Solo se envía lo que se busca, sin datos de la persona.
"""

import json
import logging
import re
import urllib.parse
import urllib.request

from . import red

log = logging.getLogger(__name__)

TIEMPO = 10
LARGO_MAS = 700  # caracteres que se leen con cada "lee más"
ARTICULOS = ("el ", "la ", "los ", "las ", "un ", "una ", "lo ", "the ", "a ", "an ")


class SinConexion(Exception):
    pass


def _agente():
    from . import VERSION

    return f"Kuruf/{VERSION} (asistente de voz accesible, software libre)"


def _json(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": _agente()})
    try:
        with red.abrir(pedido, TIEMPO) as r:  # 0.2.9: certificado seguro
            return json.loads(r.read().decode("utf-8"))
    except OSError as e:
        raise SinConexion() from e


def limpiar_tema(texto):
    """'la fotosíntesis?' -> 'fotosíntesis'."""
    t = texto.strip().strip("¿?¡!.,;:\"'").strip()
    while t.lower().startswith(ARTICULOS):
        t = t.split(" ", 1)[1] if " " in t else ""
    return t.strip()


def es_palabra_suelta(tema):
    return len(tema.split()) == 1


def buscar_titulo(tema, idioma="es"):
    """Título del artículo que mejor calza con el tema, o None."""
    q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": tema, "srlimit": 1,
                                "format": "json", "formatversion": 2})
    datos = _json(f"https://{idioma}.wikipedia.org/w/api.php?{q}")
    resultados = datos.get("query", {}).get("search", [])
    return resultados[0]["title"] if resultados else None


def resumen(titulo, idioma="es"):
    """(título, resumen corto, dirección del artículo) con la API REST de Wikipedia."""
    t = urllib.parse.quote(titulo.replace(" ", "_"), safe="")
    datos = _json(f"https://{idioma}.wikipedia.org/api/rest_v1/page/summary/{t}")
    url = datos.get("content_urls", {}).get("desktop", {}).get("page") or \
        f"https://{idioma}.wikipedia.org/wiki/{t}"
    return datos.get("title", titulo), (datos.get("extract") or "").strip(), url


def texto_completo(titulo, idioma="es"):
    """El artículo en texto simple (para "lee más")."""
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "titles": titulo,
                                "format": "json", "formatversion": 2, "redirects": 1})
    paginas = _json(f"https://{idioma}.wikipedia.org/w/api.php?{q}").get("query", {}).get("pages", [])
    texto = paginas[0].get("extract", "") if paginas else ""
    texto = re.sub(r"\n=+ *([^=\n]+?) *=+\n", r"\n\1.\n", texto)  # títulos de secciones
    return limpiar(texto)


def limpiar(texto):
    texto = texto.replace("​", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", texto).strip()


def donde_sigue(texto, resumen_leido):
    """Dónde termina, en el artículo completo, el resumen que ya se leyó."""
    final = limpiar(resumen_leido)[-60:]
    i = texto.find(final) if final else -1
    return i + len(final) if i >= 0 else 0


def trozo(texto, desde, largo=LARGO_MAS):
    """(trozo que termina en un punto, dónde sigue)."""
    if desde >= len(texto):
        return "", desde
    fin = desde + largo
    if fin >= len(texto):
        return texto[desde:].strip(), len(texto)
    punto = texto.rfind(". ", desde, fin)
    if punto <= desde:
        punto = texto.find(". ", fin)
        punto = len(texto) - 2 if punto < 0 else punto
    return texto[desde:punto + 1].strip(), punto + 2


def consultar(tema, idioma="es"):
    """Busca el tema. Devuelve un dict con titulo, resumen y url, o None si no está."""
    titulo = buscar_titulo(tema, idioma)
    if not titulo:
        return None
    titulo, extracto, url = resumen(titulo, idioma)
    extracto = limpiar(extracto)
    if not extracto:
        return None
    return {"titulo": titulo, "resumen": extracto, "url": url, "idioma": idioma, "texto": None,
            "leido": 0}
