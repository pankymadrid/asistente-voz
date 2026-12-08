# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Buscar archivos dentro del computador (nuevo en 0.2.6).

"busca el archivo presupuesto", "busca mis fotos de diciembre",
"busca documentos que digan manifiesto".

- Windows: usa el índice de Windows Search (el mismo del Explorador de
  archivos), con su proveedor OLE DB (Search.CollatorDSO) por medio de ADO.
  No se crea un índice propio, así no se gastan recursos.
- Linux: plocate/locate o tracker3, si están; si no, búsqueda simple.
- Si no hay índice: búsqueda simple por nombre en las carpetas permitidas,
  con un límite de tiempo (y se avisa).

Solo se busca dentro de las carpetas permitidas de la configuración.
"""

import datetime
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

from .entender import normalizar

log = logging.getLogger(__name__)

MAXIMO = 50              # resultados que se guardan
LIMITE_SIMPLE = 8.0      # segundos de la búsqueda simple
LEER_DE_A = 3            # resultados que se leen de una vez

TIPOS = {
    # palabra -> (tipo de Windows Search, extensiones para la búsqueda simple)
    "foto": ("picture", {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".heic", ".webp", ".tif", ".tiff"}),
    "imagen": ("picture", {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".heic", ".webp", ".tif", ".tiff"}),
    "documento": ("document", {".doc", ".docx", ".odt", ".pdf", ".txt", ".rtf", ".xls", ".xlsx", ".ods",
                               ".ppt", ".pptx", ".odp", ".md"}),
    "cancion": ("music", {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".wma", ".opus"}),
    "musica": ("music", {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".wma", ".opus"}),
    "video": ("video", {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"}),
}
SINONIMOS_TIPO = {
    "fotos": "foto", "fotografias": "foto", "fotografia": "foto", "imagenes": "imagen",
    "documentos": "documento", "canciones": "cancion", "videos": "video", "audios": "musica",
    # inglés
    "photos": "foto", "photo": "foto", "pictures": "imagen", "picture": "imagen", "images": "imagen",
    "documents": "documento", "document": "documento", "songs": "cancion", "song": "cancion",
    "music": "musica",
}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]
VERBOS = ("busca", "buscar", "buscame", "encuentra", "encuentrame", "search", "find", "look")
RELLENO = {"el", "la", "los", "las", "mis", "mi", "un", "una", "unos", "unas", "archivo", "archivos",
           "the", "my", "file", "files", "for", "a", "de", "of", "del", "llamado", "llamada", "called",
           "named", "que", "se", "llama", "llaman", "carpeta"}
CONTENIDO = ("que digan", "que diga", "que contengan", "que contenga", "que tengan la palabra",
             "que tenga la palabra", "que hablen de", "que hable de", "con el texto", "con la palabra",
             "que dicen", "that say", "that contain", "containing", "with the word", "with the text")
ORDINALES = {"primero": 1, "primera": 1, "primer": 1, "segundo": 2, "segunda": 2, "tercero": 3, "tercera": 3,
             "tercer": 3, "cuarto": 4, "cuarta": 4, "quinto": 5, "quinta": 5, "sexto": 6, "sexta": 6,
             "septimo": 7, "septima": 7, "octavo": 8, "octava": 8, "noveno": 9, "novena": 9, "decimo": 10,
             "decima": 10, "ultimo": -1, "ultima": -1,
             "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
             "eighth": 8, "ninth": 9, "tenth": 10, "last": -1}
NUMEROS_ES = {"uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
              "ocho": 8, "nueve": 9, "diez": 10}
NUMEROS_EN = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
              "nine": 9, "ten": 10}


@dataclass
class Pedido:
    nombre: str = ""          # palabras del nombre del archivo
    tipo: str = ""            # foto, documento, cancion, video...
    contenido: str = ""       # "que digan manifiesto"
    desde: datetime.date = None
    hasta: datetime.date = None
    mes_nombre: str = ""

    def vacio(self):
        return not (self.nombre or self.tipo or self.contenido or self.desde)

    def texto_busqueda(self):
        """Lo que se escribe en el cuadro de búsqueda del Explorador."""
        return self.contenido or self.nombre or ""


@dataclass
class Resultado:
    nombre: str
    carpeta: str
    ruta: str
    fecha: datetime.datetime = None


class SinIndice(Exception):
    """No se pudo usar Windows Search (servicio detenido o no instalado)."""


# ------------------------------------------------------------------ entender el pedido

def interpretar(texto, hoy=None):
    """'busca mis fotos de diciembre' -> Pedido(tipo='foto', desde=1 dic, hasta=1 ene)."""
    hoy = hoy or datetime.date.today()
    # Se compara sin tildes, pero se busca con las palabras tal como se dijeron ("canción").
    originales = _suave(texto).split()
    n = " ".join(normalizar(p) for p in originales)
    for verbo in VERBOS:
        if n == verbo or n.startswith(verbo + " "):
            originales = originales[1:]
            n = n[len(verbo):].strip()
            break
    for inicio in ("en mi computador", "en el computador"):
        if n.startswith(inicio):
            originales = originales[3:]
            n = n[len(inicio):].strip()
    pedido = Pedido()
    for marca in CONTENIDO:
        if f" {marca} " in f" {n} ":
            antes, despues = f" {n} ".split(f" {marca} ", 1)
            cuantas_antes = len(antes.split())
            pedido.contenido = " ".join(originales[cuantas_antes + len(marca.split()):])
            originales = originales[:cuantas_antes]
            n = antes.strip()
            break
    palabras = n.split()
    # Mes (y año): "de diciembre", "de diciembre de 2025", "from december".
    for i, p in enumerate(palabras):
        indice = None
        if p in MESES:
            indice = MESES.index(p)
        elif p in MONTHS:
            indice = MONTHS.index(p)
        if indice is None:
            continue
        mes = indice + 1
        anio = hoy.year if mes <= hoy.month else hoy.year - 1
        resto = palabras[i + 1:]
        usadas = 1
        if len(resto) >= 2 and resto[0] in ("de", "del") and resto[1].isdigit():
            anio, usadas = int(resto[1]), 3
        elif resto and resto[0].isdigit() and len(resto[0]) == 4:
            anio, usadas = int(resto[0]), 2
        pedido.desde = datetime.date(anio, mes, 1)
        pedido.hasta = datetime.date(anio + (mes == 12), mes % 12 + 1, 1)
        pedido.mes_nombre = f"{MESES[indice]} de {anio}"
        inicio = i - 1 if i > 0 and palabras[i - 1] in ("de", "del", "from", "in") else i
        palabras = palabras[:inicio] + palabras[i + usadas:]
        originales = originales[:inicio] + originales[i + usadas:]
        break
    resto = []
    for p, original in zip(palabras, originales):
        base = SINONIMOS_TIPO.get(p, p)
        if base in TIPOS and not pedido.tipo:
            pedido.tipo = base
        elif p not in RELLENO:
            resto.append(original)
    pedido.nombre = " ".join(resto)
    return pedido


def _suave(texto):
    """Minúsculas y sin signos, pero con tildes: '¿Canción?' -> 'canción'."""
    texto = texto.lower()
    return " ".join("".join(c if c.isalnum() else " " for c in texto).split())


def numero_de_resultado(texto):
    """'abre el número dos' -> 2; 'el segundo' -> 2; 'el último' -> -1; None si no hay."""
    from .numeros import palabras_a_cifras

    n = normalizar(texto)
    for palabra in n.split():
        if palabra in ORDINALES:
            return ORDINALES[palabra]
    # Solo cuenta un número que va después de "número" o "resultado" ("una foto" no es el 1).
    cifras = palabras_a_cifras(n)
    for palabra, valor in list(NUMEROS_ES.items()) + list(NUMEROS_EN.items()):
        cifras = re.sub(rf"\b{palabra}\b", str(valor), cifras)
    m = re.search(r"\b(?:numero|resultado|number|result|no)\s+(\d+)\b", cifras)
    return int(m.group(1)) if m else None


# ------------------------------------------------------------------ Windows Search

def _sql_texto(texto):
    return texto.replace("'", "''")


def consulta_sql(pedido, carpetas, maximo=MAXIMO):
    """La consulta para Windows Search (se puede probar sin Windows)."""
    condiciones = []
    alcance = " OR ".join(f"SCOPE='file:{_sql_texto(Path(c).as_posix())}'" for c in carpetas)
    if alcance:
        condiciones.append(f"({alcance})")
    for palabra in pedido.nombre.split():
        condiciones.append(f"System.FileName LIKE '%{_sql_texto(palabra)}%'")
    if pedido.tipo:
        condiciones.append(f"System.Kind = '{TIPOS[pedido.tipo][0]}'")
    if pedido.contenido:
        condiciones.append(f"FREETEXT('{_sql_texto(pedido.contenido)}')")
    if pedido.desde:
        condiciones.append(f"System.ItemDate >= '{pedido.desde:%Y-%m-%d} 00:00:00'")
        condiciones.append(f"System.ItemDate < '{pedido.hasta:%Y-%m-%d} 00:00:00'")
    if not pedido.nombre:
        condiciones.append("System.ItemType <> 'Directory'")
    return (f"SELECT TOP {maximo} System.ItemNameDisplay, System.ItemFolderPathDisplay, "
            f"System.ItemUrl, System.DateModified FROM SystemIndex WHERE "
            + " AND ".join(condiciones) + " ORDER BY System.DateModified DESC")


def ruta_de_url(url):
    """'file:C:/Users/x/a%20b.txt' -> ruta de Windows con espacios y barras normales."""
    if url.lower().startswith("file:"):
        url = url[5:]
    url = urllib.parse.unquote(url).lstrip("/") if url.startswith("///") else urllib.parse.unquote(url)
    return str(Path(url))


def _buscar_windows_search(pedido, carpetas):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        conexion = win32com.client.Dispatch("ADODB.Connection")
        conexion.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows';")
    except Exception as e:
        raise SinIndice() from e
    resultados = []
    try:
        registros = win32com.client.Dispatch("ADODB.Recordset")
        registros.Open(consulta_sql(pedido, carpetas), conexion)
        while not registros.EOF:
            campos = registros.Fields
            fecha = campos.Item("System.DateModified").Value
            try:
                fecha = datetime.datetime(fecha.year, fecha.month, fecha.day, fecha.hour, fecha.minute)
            except (AttributeError, ValueError, TypeError):
                fecha = None
            # System.ItemUrl tiene la ruta real ("C:/Users/..."); las rutas "Display" vienen
            # traducidas ("C:\Usuarios\...") y no sirven para abrir el archivo.
            ruta = ruta_de_url(campos.Item("System.ItemUrl").Value or "")
            try:  # el índice guarda la hora universal: la del archivo es la hora local
                fecha = datetime.datetime.fromtimestamp(os.stat(ruta).st_mtime)
            except OSError:
                pass
            resultados.append(Resultado(campos.Item("System.ItemNameDisplay").Value or Path(ruta).name,
                                        str(Path(ruta).parent), ruta, fecha))
            registros.MoveNext()
        registros.Close()
    except Exception as e:
        raise SinIndice() from e
    finally:
        try:
            conexion.Close()
        except Exception:
            pass
    return resultados


# ------------------------------------------------------------------ Linux

def _buscar_linux_indice(pedido, carpetas):
    """plocate/locate (por nombre) o tracker3 (por contenido). None si no hay ninguno."""
    if pedido.contenido and shutil.which("tracker3"):
        r = subprocess.run(["tracker3", "search", "--disable-color", "-l", str(MAXIMO), pedido.contenido],
                           capture_output=True, text=True, timeout=20)
        rutas = [urllib.parse.unquote(m) for m in re.findall(r"file://(\S+)", r.stdout)]
    elif pedido.nombre and (shutil.which("plocate") or shutil.which("locate")):
        programa = shutil.which("plocate") or shutil.which("locate")
        patron = "*" + "*".join(pedido.nombre.split()) + "*"
        r = subprocess.run([programa, "-i", "-l", "2000", patron], capture_output=True, text=True, timeout=20)
        rutas = r.stdout.splitlines()
    else:
        return None
    resultados = []
    for ruta in rutas:
        p = Path(ruta)
        if not any(_dentro(p, c) for c in carpetas) or not _cumple(p, pedido, por_nombre=False):
            continue
        resultados.append(_resultado_de(p))
        if len(resultados) >= MAXIMO:
            break
    resultados.sort(key=lambda r: r.fecha or datetime.datetime.min, reverse=True)
    return resultados


# ------------------------------------------------------------------ búsqueda simple

def _dentro(ruta, carpeta):
    try:
        Path(ruta).resolve().relative_to(Path(carpeta).resolve())
        return True
    except (ValueError, OSError):
        return False


def _resultado_de(p):
    try:
        fecha = datetime.datetime.fromtimestamp(p.stat().st_mtime)
    except OSError:
        fecha = None
    return Resultado(p.name, str(p.parent), str(p), fecha)


def _cumple(p, pedido, por_nombre=True):
    if pedido.tipo and p.suffix.lower() not in TIPOS[pedido.tipo][1]:
        return False
    if por_nombre and pedido.nombre:
        nombre = normalizar(p.stem)
        if not all(normalizar(palabra) in nombre for palabra in pedido.nombre.split()):
            return False
    if pedido.desde:
        try:
            fecha = datetime.date.fromtimestamp(p.stat().st_mtime)
        except OSError:
            return False
        if not pedido.desde <= fecha < pedido.hasta:
            return False
    return True


def busqueda_simple(pedido, carpetas, limite=LIMITE_SIMPLE):
    """Recorre las carpetas permitidas buscando por nombre, tipo y mes. (resultados, se cortó)."""
    fin = time.time() + limite
    resultados = []
    cortado = False
    for carpeta in carpetas:
        for raiz, carpetas_hijas, archivos in os.walk(carpeta):
            carpetas_hijas[:] = [c for c in carpetas_hijas if not c.startswith((".", "$"))
                                 and c not in ("node_modules", "AppData", "__pycache__")]
            for nombre in archivos:
                p = Path(raiz) / nombre
                if _cumple(p, pedido):
                    resultados.append(_resultado_de(p))
            if time.time() > fin:
                cortado = True
                break
        if cortado:
            break
    resultados.sort(key=lambda r: r.fecha or datetime.datetime.min, reverse=True)
    return resultados[:MAXIMO], cortado


# ------------------------------------------------------------------ todo junto

def buscar(pedido, carpetas):
    """(resultados, forma) con forma = 'indice', 'simple' o 'simple_cortada'."""
    carpetas = [c for c in carpetas if c and os.path.isdir(c)]
    if not carpetas:
        return [], "sin_carpetas"
    if sys.platform == "win32":
        try:
            return _buscar_windows_search(pedido, carpetas), "indice"
        except SinIndice:
            log.exception("Windows Search no está disponible: búsqueda simple")
    else:
        try:
            r = _buscar_linux_indice(pedido, carpetas)
            if r is not None:
                return r, "indice"
        except (OSError, subprocess.SubprocessError):
            log.exception("No se pudo usar locate o tracker")
    resultados, cortado = busqueda_simple(pedido, carpetas)
    return resultados, "simple_cortada" if cortado else "simple"


def url_explorador(pedido, carpetas):
    """Dirección search-ms: para mostrar la búsqueda en el Explorador de archivos."""
    partes = [f"query={urllib.parse.quote(pedido.texto_busqueda() or '*')}"]
    for c in carpetas[:1]:
        partes.append(f"crumb=location:{urllib.parse.quote(c)}")
    if pedido.tipo:
        partes.append(f"crumb=kind:{TIPOS[pedido.tipo][0]}")
    return "search-ms:" + "&".join(partes)


def decir_fecha(fecha, idioma="es"):
    if fecha is None:
        return ""
    if idioma == "en":
        return f"{fecha:%B} {fecha.day}, {fecha.year}"
    return f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def decir_resultado(i, r, idioma="es"):
    carpeta = Path(r.carpeta).name or r.carpeta
    fecha = decir_fecha(r.fecha, idioma)
    if idioma == "en":
        return f"{i}: {r.nombre}, in {carpeta}" + (f", {fecha}" if fecha else "")
    return f"{i}: {r.nombre}, en {carpeta}" + (f", del {fecha}" if fecha else "")
