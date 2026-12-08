# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Buscar en internet (nuevo en 0.2.6).

"busca en internet recetas de humitas", "googlea el clima de Santiago",
"busca en YouTube Los Prisioneros". Abre el navegador predeterminado del equipo
con la búsqueda. El buscador se elige en la configuración (por defecto Google).
"""

import urllib.parse
import webbrowser

BUSCADORES = {
    "google": "https://www.google.com/search?q={q}",
    "duckduckgo": "https://duckduckgo.com/?q={q}",
    "bing": "https://www.bing.com/search?q={q}",
    "youtube": "https://www.youtube.com/results?search_query={q}",
    "wikipedia": "https://{idioma}.wikipedia.org/w/index.php?search={q}",
}
NOMBRES = {"google": "Google", "duckduckgo": "DuckDuckGo", "bing": "Bing", "youtube": "YouTube",
           "wikipedia": "Wikipedia"}
# Frase con que empieza la orden -> buscador que pide ("" = el de la configuración).
FRASES_BUSCADOR = {
    "googlea": "google", "googlear": "google", "busca en google": "google", "buscar en google": "google",
    "google": "google", "busca en youtube": "youtube", "buscar en youtube": "youtube",
    "pon en youtube": "youtube", "busca en duckduckgo": "duckduckgo", "busca en bing": "bing",
    "busca en wikipedia": "wikipedia", "buscar en wikipedia": "wikipedia",
    "search youtube for": "youtube", "search on youtube": "youtube", "search youtube": "youtube",
    "search google for": "google", "search on google": "google", "google it": "google",
    "search wikipedia for": "wikipedia", "search on wikipedia": "wikipedia",
}


def buscador_pedido(texto):
    """El buscador que se nombra en la orden, o "" si no se nombra."""
    from .entender import normalizar

    n = normalizar(texto)
    mejor = ""
    for frase, buscador in FRASES_BUSCADOR.items():
        if (n == frase or n.startswith(frase + " ")) and len(frase) > len(mejor):
            mejor = frase
    return FRASES_BUSCADOR.get(mejor, "")


def direccion(buscador, consulta, idioma="es"):
    plantilla = BUSCADORES.get(buscador, BUSCADORES["google"])
    return plantilla.format(q=urllib.parse.quote_plus(consulta.strip()), idioma=idioma)


def abrir(url):
    """Abre la dirección en el navegador predeterminado del equipo."""
    webbrowser.open(url)
