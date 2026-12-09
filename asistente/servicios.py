# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Conexiones a servicios de información (configuración avanzada, nuevo en 0.2.6).

Ninguna viene conectada: todas están apagadas y cada una se activa a mano en
"Configuración avanzada...". Las claves de API se guardan cifradas, igual que
las de IA (credenciales.py), nunca en config.ini.

Funcionan desde 0.2.6 (servicios gratuitos y sin clave):
  - clima y calidad del aire / radiación UV: Open-Meteo (datos CC BY 4.0);
  - monedas e indicadores de Chile: mindicador.cl;
  - noticias y podcasts: fuentes RSS que elige la persona;
  - radios en línea: directorio libre radio-browser.info;
  - farmacias de turno: lista oficial del Ministerio de Salud de Chile.
Quedan preparadas (la ventana, las casillas y la estructura; la conexión real
llega en otra versión): bolsa, sismos y alertas, transporte, deportes,
traductor en línea y correo electrónico (solo lectura).

Solo se envía lo necesario para la consulta (por ejemplo, el nombre de la
ciudad), sin datos de la persona.
"""

import json
import logging
import urllib.parse
from dataclasses import dataclass, field

log = logging.getLogger(__name__)

TIEMPO_ESPERA = 10  # segundos


@dataclass
class Servicio:
    nombre: str
    descripcion: str
    funciona: bool = False          # False: preparada (todavía sin conexión real)
    clave_api: bool = False         # necesita una clave o contraseña (se guarda cifrada)
    campos: list = field(default_factory=list)  # [(campo, etiqueta)]
    fuente: str = ""


SERVICIOS = {
    "clima": Servicio("Clima", "El tiempo de hoy y mañana en tu ciudad (Open-Meteo, gratuito y sin clave).",
                      True, False, [("ciudad", "Ciudad")], "Open-Meteo"),
    "bolsa": Servicio("Bolsa de valores", "Índices y acciones (necesita un servicio con clave de API).",
                      False, True, [("simbolos", "Índices o acciones, separados por coma (por ejemplo IPSA, AAPL)")]),
    "monedas": Servicio("Valor de monedas e indicadores", "Dólar, euro, UF y UTM en Chile (mindicador.cl, sin clave).",
                        True, False, [], "mindicador.cl"),
    "noticias": Servicio("Noticias", "Titulares de las fuentes RSS que elijas.",
                         True, False, [("fuentes", "Direcciones RSS, separadas por |")], "RSS"),
    "sismos": Servicio("Sismos y alertas de emergencia",
                       "Último sismo (Centro Sismológico Nacional) y alertas de SENAPRED.", False, False, []),
    "farmacias": Servicio("Farmacias de turno", "Farmacias de turno de tu comuna (Ministerio de Salud de Chile).",
                          True, False, [("comuna", "Comuna")], "Ministerio de Salud de Chile"),
    "transporte": Servicio("Transporte", "Tiempo de llegada de buses a un paradero de Santiago (Red Movilidad).",
                           False, True, [("paradero", "Código del paradero (por ejemplo PA433)")]),
    "aire": Servicio("Calidad del aire y radiación UV", "Calidad del aire e índice UV de tu ciudad (Open-Meteo).",
                     True, False, [("ciudad", "Ciudad (si está vacía, la del clima)")], "Open-Meteo"),
    "deportes": Servicio("Resultados deportivos", "Resultados del equipo o selección que elijas.",
                         False, True, [("equipo", "Equipo o selección")]),
    "radios": Servicio("Radios en línea", "Di: pon radio Bío-Bío (directorio libre radio-browser).",
                       True, False, [], "radio-browser.info"),
    "podcasts": Servicio("Podcasts", "Último episodio de los podcasts que sigas (RSS).",
                         True, False, [("fuentes", "Direcciones RSS de los podcasts, separadas por |")], "RSS"),
    "traductor": Servicio("Traductor en línea", "Traducir textos largos (necesita un servicio con clave).",
                          False, True, [("idioma", "Idioma de destino (por ejemplo inglés)")]),
    "correo": Servicio("Correo electrónico",
                       "¿Tengo correos nuevos? Solo lectura: no envía ni borra. Pide permiso antes de leer "
                       "un correo. Usa IMAP con una contraseña de aplicación.",
                       False, True, [("servidor", "Servidor IMAP (por ejemplo imap.gmail.com)"),
                                     ("usuario", "Usuario o correo")]),
}


class SinConexion(Exception):
    """No se pudo llegar al servicio (sin internet o el servicio no respondió)."""


class SinDatos(Exception):
    """El servicio respondió, pero no tiene lo que se pidió."""


def _agente():
    from . import VERSION

    return f"Kuruf/{VERSION} (asistente de voz accesible, software libre)"


def leer_url(url, tiempo=TIEMPO_ESPERA):
    import urllib.request

    from . import red

    pedido = urllib.request.Request(url, headers={"User-Agent": _agente()})
    try:
        with red.abrir(pedido, tiempo) as r:  # 0.2.9: certificado seguro
            return r.read()
    except OSError as e:
        raise SinConexion() from e


def leer_json(url, tiempo=TIEMPO_ESPERA):
    try:
        return json.loads(leer_url(url, tiempo).decode("utf-8-sig"))
    except ValueError as e:
        raise SinDatos() from e


# ------------------------------------------------------------------ clima (Open-Meteo)

# Códigos del tiempo de la Organización Meteorológica Mundial (los usa Open-Meteo).
TIEMPO_ES = {0: "despejado", 1: "casi despejado", 2: "parcialmente nublado", 3: "nublado",
             45: "con niebla", 48: "con niebla", 51: "con llovizna débil", 53: "con llovizna",
             55: "con llovizna intensa", 61: "con lluvia débil", 63: "con lluvia", 65: "con lluvia intensa",
             71: "con nieve débil", 73: "con nieve", 75: "con nieve intensa", 80: "con chubascos",
             81: "con chubascos", 82: "con chubascos fuertes", 95: "con tormenta", 96: "con tormenta y granizo",
             99: "con tormenta y granizo"}
TIEMPO_EN = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "foggy", 48: "foggy",
             51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain",
             65: "heavy rain", 71: "light snow", 73: "snow", 75: "heavy snow", 80: "showers", 81: "showers",
             82: "heavy showers", 95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail"}


def ubicar(ciudad, idioma="es"):
    """(nombre, latitud, longitud) de una ciudad con el buscador de Open-Meteo."""
    q = urllib.parse.urlencode({"name": ciudad, "count": 1, "language": idioma, "format": "json"})
    datos = leer_json(f"https://geocoding-api.open-meteo.com/v1/search?{q}")
    lugares = datos.get("results") or []
    if not lugares:
        raise SinDatos(ciudad)
    lugar = lugares[0]
    return lugar.get("name", ciudad), lugar["latitude"], lugar["longitude"]


def datos_clima(ciudad, idioma="es"):
    nombre, lat, lon = ubicar(ciudad, idioma)
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 2,
        "current": "temperature_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max"})
    return nombre, leer_json(f"https://api.open-meteo.com/v1/forecast?{q}")


def frase_clima(nombre, datos, idioma="es"):
    actual = datos.get("current", {})
    diario = datos.get("daily", {})
    tabla = TIEMPO_EN if idioma == "en" else TIEMPO_ES
    temp = round(actual.get("temperature_2m", 0))
    cielo = tabla.get(actual.get("weather_code"), "")
    maxima = [round(x) for x in diario.get("temperature_2m_max", [])]
    minima = [round(x) for x in diario.get("temperature_2m_min", [])]
    codigos = diario.get("weather_code", [])
    lluvia = diario.get("precipitation_probability_max", [])
    if idioma == "en":
        frase = f"In {nombre} it is {temp} degrees" + (f" and {cielo}" if cielo else "") + "."
        if maxima and minima:
            frase += f" Today: high {maxima[0]}, low {minima[0]}."
        if len(maxima) > 1:
            frase += f" Tomorrow: {tabla.get(codigos[1], '')}, high {maxima[1]}, low {minima[1]}."
        return frase + " Weather data by Open-Meteo."
    frase = f"En {nombre} hay {temp} grados" + (f" y está {cielo}" if cielo else "") + "."
    if maxima and minima:
        frase += f" Hoy: máxima {maxima[0]}, mínima {minima[0]}."
        if lluvia and lluvia[0] is not None and lluvia[0] >= 30:
            frase += f" Probabilidad de lluvia: {lluvia[0]} por ciento."
    if len(maxima) > 1:
        cielo_manana = tabla.get(codigos[1], "") if len(codigos) > 1 else ""
        frase += f" Mañana: {cielo_manana + ', ' if cielo_manana else ''}máxima {maxima[1]}, mínima {minima[1]}."
    return frase + " Datos de Open-Meteo."


def clima(ciudad, idioma="es"):
    nombre, datos = datos_clima(ciudad, idioma)
    return frase_clima(nombre, datos, idioma)


# ------------------------------------------------------------------ calidad del aire y UV

def nivel_aire(indice, idioma="es"):
    """Índice europeo de calidad del aire -> palabra."""
    niveles = ((20, "buena", "good"), (40, "aceptable", "fair"), (60, "regular", "moderate"),
               (80, "mala", "poor"), (100, "muy mala", "very poor"))
    for tope, es, en in niveles:
        if indice <= tope:
            return en if idioma == "en" else es
    return "extremely poor" if idioma == "en" else "pésima"


def nivel_uv(uv, idioma="es"):
    niveles = ((2, "bajo", "low"), (5, "moderado", "moderate"), (7, "alto", "high"), (10, "muy alto", "very high"))
    for tope, es, en in niveles:
        if uv <= tope:
            return en if idioma == "en" else es
    return "extreme" if idioma == "en" else "extremo"


def aire(ciudad, idioma="es"):
    nombre, lat, lon = ubicar(ciudad, idioma)
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "timezone": "auto",
                                "current": "european_aqi,uv_index"})
    actual = leer_json(f"https://air-quality-api.open-meteo.com/v1/air-quality?{q}").get("current", {})
    indice, uv = actual.get("european_aqi"), actual.get("uv_index")
    if indice is None and uv is None:
        raise SinDatos(ciudad)
    partes = []
    if idioma == "en":
        if indice is not None:
            partes.append(f"Air quality in {nombre} is {nivel_aire(indice, 'en')} (index {round(indice)})")
        if uv is not None:
            partes.append(f"UV index {round(uv)}, {nivel_uv(uv, 'en')}")
        return ". ".join(partes) + ". Data by Open-Meteo."
    if indice is not None:
        partes.append(f"La calidad del aire en {nombre} es {nivel_aire(indice)} (índice {round(indice)})")
    if uv is not None:
        partes.append(f"Índice UV {round(uv)}, {nivel_uv(uv)}")
    return ". ".join(partes) + ". Datos de Open-Meteo."


# ------------------------------------------------------------------ monedas (mindicador.cl)

def _pesos(valor, idioma="es"):
    entero = int(valor)
    centavos = round((valor - entero) * 100)
    miles = f"{entero:,}".replace(",", "." if idioma != "en" else ",")
    if idioma == "en":
        return f"{miles}.{centavos:02d} pesos" if centavos else f"{miles} pesos"
    return f"{miles} pesos con {centavos}" if centavos else f"{miles} pesos"


def frase_monedas(datos, cuales=None, idioma="es"):
    nombres = {"dolar": ("dólar", "dollar"), "euro": ("euro", "euro"), "uf": ("UF", "UF"),
               "utm": ("UTM", "UTM")}
    cuales = cuales or list(nombres)
    partes = []
    for clave in cuales:
        valor = (datos.get(clave) or {}).get("valor")
        if valor is None:
            continue
        nombre = nombres[clave][1 if idioma == "en" else 0]
        partes.append(f"{nombre}: {_pesos(float(valor), idioma)}")
    if not partes:
        raise SinDatos("monedas")
    fuente = "Source: mindicador.cl." if idioma == "en" else "Fuente: mindicador.cl."
    return "; ".join(partes) + ". " + fuente


def monedas(cuales=None, idioma="es"):
    return frase_monedas(leer_json("https://mindicador.cl/api"), cuales, idioma)


# ------------------------------------------------------------------ RSS: noticias y podcasts

def leer_rss(texto_xml):
    """[(título, fecha, enlace)] de un RSS o Atom."""
    import xml.etree.ElementTree as ET

    raiz = ET.fromstring(texto_xml)
    elementos = []
    for item in raiz.iter():
        etiqueta = item.tag.rsplit("}", 1)[-1]
        if etiqueta not in ("item", "entry"):
            continue
        datos = {hijo.tag.rsplit("}", 1)[-1]: hijo for hijo in item}
        titulo = (datos.get("title").text or "").strip() if datos.get("title") is not None else ""
        fecha = ""
        for nombre in ("pubDate", "published", "updated"):
            if datos.get(nombre) is not None and datos[nombre].text:
                fecha = datos[nombre].text.strip()
                break
        enlace = ""
        if datos.get("link") is not None:
            enlace = (datos["link"].text or datos["link"].get("href") or "").strip()
        if datos.get("enclosure") is not None:
            enlace = datos["enclosure"].get("url", enlace)
        if titulo:
            elementos.append((titulo, fecha, enlace))
    return elementos


def fuentes_rss(texto):
    return [f.strip() for f in (texto or "").split("|") if f.strip()]


def noticias(fuentes, cuantas=5):
    titulares = []
    for url in fuentes_rss(fuentes):
        try:
            titulares += [titulo for titulo, _, _ in leer_rss(leer_url(url))[:cuantas]]
        except SinConexion:
            raise
        except Exception:
            log.exception("No se pudo leer la fuente RSS %s", url)
    if not titulares:
        raise SinDatos("noticias")
    return titulares[:cuantas]


def podcasts(fuentes):
    """[(nombre del podcast, último episodio, enlace del audio)]."""
    import xml.etree.ElementTree as ET

    resultado = []
    for url in fuentes_rss(fuentes):
        try:
            texto = leer_url(url)
            canal = ET.fromstring(texto).find("channel")
            nombre = canal.findtext("title", "").strip() if canal is not None else url
            episodios = leer_rss(texto)
            if episodios:
                resultado.append((nombre, episodios[0][0], episodios[0][2]))
        except SinConexion:
            raise
        except Exception:
            log.exception("No se pudo leer el podcast %s", url)
    if not resultado:
        raise SinDatos("podcasts")
    return resultado


# ------------------------------------------------------------------ radios (radio-browser.info)

def buscar_radio(nombre):
    """(nombre, dirección para escuchar) de la radio más escuchada con ese nombre."""
    q = urllib.parse.quote(nombre)
    estaciones = leer_json(f"https://all.api.radio-browser.info/json/stations/byname/{q}"
                           "?limit=5&hidebroken=true&order=clickcount&reverse=true")
    for e in estaciones:
        url = e.get("url_resolved") or e.get("url")
        if url:
            return e.get("name", nombre).strip(), url
    raise SinDatos(nombre)


# ------------------------------------------------------------------ farmacias de turno (MINSAL)

URL_FARMACIAS = "https://midas.minsal.cl/farmacia_v2/WS/getLocalesTurnos.php"


def farmacias(comuna, maximo=3, datos=None):
    from .entender import normalizar

    if datos is None:
        datos = leer_json(URL_FARMACIAS, tiempo=20)
    buscada = normalizar(comuna)
    locales = [d for d in datos if normalizar(d.get("comuna_nombre", "")) == buscada]
    if not locales:
        raise SinDatos(comuna)
    partes = []
    for d in locales[:maximo]:
        nombre = d.get("local_nombre", "").strip().title()
        direccion = d.get("local_direccion", "").strip().title()
        abre, cierra = d.get("funcionamiento_hora_apertura", ""), d.get("funcionamiento_hora_cierre", "")
        horario = f", de {abre[:5]} a {cierra[:5]}" if abre and cierra else ""
        partes.append(f"{nombre}, {direccion}{horario}")
    return len(locales), partes
