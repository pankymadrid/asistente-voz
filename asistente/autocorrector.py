# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Autocorrector de la consola (nuevo en 0.2.8), parecido al teclado del celular.

- Al terminar una palabra, si está mal escrita y hay una corrección clara, la
  cambia ("corregido: Chrome"). Retroceso justo después la deshace.
- Otras sugerencias para la palabra actual (Control derecho + flecha abajo).
- Palabras conocidas: el diccionario español de RLA-ES (el de LibreOffice,
  licencia GPL 3+, LGPL 3+ o MPL 1.1+, ver LICENCIAS.md), las palabras de las
  órdenes de Kuruf, los nombres de programas instalados, los nombres propios de
  la configuración y las palabras que agregue la persona ("agrega esta palabra").

Liviano: del diccionario (574 mil palabras) se cargan solo sus huellas numéricas
(4 MB de memoria en vez de 60) y cada palabra se revisa en milésimas de segundo.
"""

import difflib
import logging
import threading
import unicodedata
import zlib

from .configuracion import PROYECTO, carpeta_datos

log = logging.getLogger(__name__)

ARCHIVO_DICCIONARIO = {"es": PROYECTO / "diccionarios" / "palabras_es.huellas.npy"}
ARCHIVO_PROPIAS = "palabras_propias.txt"
LETRAS = "abcdefghijklmnopqrstuvwxyzáéíóúüñ"
MINIMO_LETRAS = 3          # palabras más cortas no se corrigen
MAX_DISTANCIA_KURUF = 2    # las palabras de Kuruf (órdenes y programas) admiten 2 errores


def sin_tildes(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def distancia(a, b, tope=3):
    """Distancia de edición (Damerau-Levenshtein simple), cortando en 'tope'."""
    if abs(len(a) - len(b)) > tope:
        return tope + 1
    anterior2, anterior = None, list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            costo = 0 if ca == cb else 1
            actual[j] = min(anterior[j] + 1, actual[j - 1] + 1, anterior[j - 1] + costo)
            if (anterior2 is not None and i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb):
                actual[j] = min(actual[j], anterior2[j - 2] + 1)
        if min(actual) > tope:
            return tope + 1
        anterior2, anterior = anterior, actual
    return anterior[-1]


def ediciones1(palabra):
    """Todas las palabras a un error de distancia (estilo Norvig)."""
    cortes = [(palabra[:i], palabra[i:]) for i in range(len(palabra) + 1)]
    borradas = [a + b[1:] for a, b in cortes if b]
    traspuestas = [a + b[1] + b[0] + b[2:] for a, b in cortes if len(b) > 1]
    cambiadas = [a + c + b[1:] for a, b in cortes if b for c in LETRAS if c != b[0]]
    insertadas = [a + c + b for a, b in cortes for c in LETRAS]
    return borradas, traspuestas, cambiadas, insertadas


def huella(palabra):
    """Número de 64 bits de una palabra (igual que en herramientas/crear_diccionario.py)."""
    datos = palabra.encode("utf-8")
    return (zlib.crc32(datos) << 32) | zlib.adler32(datos)


class Diccionario:
    """Huellas numéricas ordenadas de las palabras (4 MB): se revisan muchas palabras a
    la vez con numpy.searchsorted. La lista de palabras no hace falta para corregir:
    las candidatas se generan y solo se pregunta si existen."""

    def __init__(self, archivo=None):
        self.archivo = archivo
        self._huellas = None
        self.listo = threading.Event()

    def cargar(self):
        try:
            if self.archivo is not None and self.archivo.exists():
                import numpy as np

                self._huellas = np.load(self.archivo)
                log.info("Diccionario del autocorrector: %d palabras", len(self._huellas))
        except Exception:
            log.exception("No se pudo cargar el diccionario del autocorrector")
        finally:
            self.listo.set()

    def cargar_en_segundo_plano(self):
        threading.Thread(target=self.cargar, daemon=True, name="diccionario").start()

    def __len__(self):
        return 0 if self._huellas is None else len(self._huellas)

    def existen(self, palabras):
        """Las palabras de la lista que están en el diccionario."""
        if self._huellas is None or not palabras:
            return []
        import numpy as np

        buscadas = np.array([huella(p) for p in palabras], dtype=np.uint64)
        i = np.searchsorted(self._huellas, buscadas)
        i[i >= len(self._huellas)] = 0
        hay = self._huellas[i] == buscadas
        return [p for p, h in zip(palabras, hay) if h]

    def __contains__(self, palabra):
        return bool(self.existen([palabra]))


class Autocorrector:
    def __init__(self, idioma="es", vocabulario=None, carpeta=None):
        self.idioma = idioma
        self.diccionario = Diccionario(ARCHIVO_DICCIONARIO.get(idioma))
        self._vocabulario = vocabulario or (lambda: [])
        self.carpeta = carpeta
        self.propias = set()
        self._kuruf = None
        self.cargar_propias()

    # ------------------------------------------------------------ palabras

    def preparar(self, en_segundo_plano=True):
        if self.diccionario.listo.is_set() or self.diccionario._huellas is not None:
            return
        if en_segundo_plano:
            self.diccionario.cargar_en_segundo_plano()
        else:
            self.diccionario.cargar()

    def _archivo_propias(self):
        return (self.carpeta or carpeta_datos()) / ARCHIVO_PROPIAS

    def cargar_propias(self):
        try:
            texto = self._archivo_propias().read_text(encoding="utf-8-sig")
            self.propias = {p.strip() for p in texto.splitlines() if p.strip()}
        except OSError:
            self.propias = set()

    def agregar(self, palabra):
        """"Agrega esta palabra": queda guardada solo en este computador."""
        palabra = palabra.strip()
        if not palabra:
            return False
        self.propias.add(palabra)
        self._kuruf = None
        archivo = self._archivo_propias()
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text("\n".join(sorted(self.propias)) + "\n", encoding="utf-8")
        return True

    def palabras_kuruf(self):
        """{forma sin tildes: forma bonita} de órdenes, programas, nombres y palabras propias."""
        if self._kuruf is None:
            tabla = {}
            for texto in list(self._vocabulario()) + sorted(self.propias):
                for palabra in str(texto).split():
                    palabra = palabra.strip("¿?¡!.,;:()\"'")
                    if len(palabra) >= 2 and not any(c.isdigit() for c in palabra):
                        tabla.setdefault(sin_tildes(palabra), palabra)
            self._kuruf = tabla
        return self._kuruf

    def olvidar_vocabulario(self):
        self._kuruf = None

    def conocida(self, palabra):
        minus = palabra.lower()
        # Sin importar mayúsculas: "chrome" y "Chrome" son la misma palabra de Kuruf.
        if any(v.lower() == minus for v in self.palabras_kuruf().values()) or palabra in self.propias:
            return True
        if any(p.lower() == minus for p in self.propias):
            return True
        return minus in self.diccionario or palabra in self.diccionario

    # ------------------------------------------------------------ corregir

    def _candidatas(self, palabra, cuantas=6):
        """[(corrección, prioridad)], de la más probable a la menos (menor es mejor)."""
        if not palabra:
            return []
        minus = palabra.lower()
        base = sin_tildes(minus)
        puntajes = {}  # forma -> (prioridad, orden); menor es mejor

        def anotar(forma, prioridad):
            if forma.lower() == minus:
                return
            if forma not in puntajes or prioridad < puntajes[forma][0]:
                puntajes[forma] = (prioridad, len(puntajes))

        # 1. Palabras de Kuruf (órdenes, programas, nombres, propias): hasta 2 errores.
        for llave, bonita in self.palabras_kuruf().items():
            d = 0 if llave == base else distancia(base, llave, MAX_DISTANCIA_KURUF)
            if d <= MAX_DISTANCIA_KURUF and (d < 2 or len(base) >= 4):
                if d < 2:
                    anotar(bonita, d * 1.5)  # 0: solo tildes; 1,5: un error
                else:  # dos errores: gana si se parece mucho ("crom" -> "Chrome")
                    parecido = difflib.SequenceMatcher(None, base, llave).ratio()
                    anotar(bonita, 2.5 if parecido >= 0.75 else 4)
        # 2. Diccionario: a un error, prefiriendo las tildes, las letras cambiadas de lugar
        #    y las que faltan.
        if len(self.diccionario):
            borradas, traspuestas, cambiadas, insertadas = ediciones1(minus)
            for prioridad, grupo in ((2, traspuestas), (3, insertadas), (3, borradas), (5, cambiadas)):
                for forma in self.diccionario.existen(grupo):
                    if sin_tildes(forma) == base:
                        p = 1
                    elif _error_de_sonido(minus, forma):
                        p = 2.5  # s/c/z, b/v, y/ll, g/j o una h de más o de menos
                    else:
                        p = prioridad
                    anotar(forma, p)
        ordenadas = sorted(puntajes, key=lambda f: puntajes[f])
        return [(_igual_mayusculas(palabra, f), puntajes[f][0]) for f in ordenadas[:cuantas]]

    def sugerencias(self, palabra, cuantas=6):
        """Correcciones posibles, de la más probable a la menos."""
        return [f for f, _ in self._candidatas(palabra, cuantas)]

    def corregir(self, palabra):
        """La corrección clara de una palabra, o None si está bien o hay dudas."""
        if (len(palabra) < MINIMO_LETRAS or any(c.isdigit() for c in palabra)
                or not any(c.isalpha() for c in palabra)):
            return None
        if self.conocida(palabra):
            return None
        if not len(self.diccionario) and not self.palabras_kuruf():
            return None
        opciones = self._candidatas(palabra, cuantas=3)
        if not opciones:
            return None
        if len(opciones) == 1 or opciones[0][1] < opciones[1][1]:
            return opciones[0][0]  # clara: una sola, o claramente mejor que la segunda
        return None

    def palabra_dudosa(self, texto):
        """La primera palabra de 'texto' que no se conoce (para avisar), o None."""
        for palabra in texto.split():
            limpia = palabra.strip("¿?¡!.,;:()\"'")
            if (len(limpia) >= MINIMO_LETRAS and limpia.isalpha() and not self.conocida(limpia)):
                return limpia
        return None


PARES_DE_SONIDO = {frozenset(p) for p in ("sc", "sz", "cz", "bv", "gj", "yi", "xs", "kc", "qk")}


def _error_de_sonido(escrita, forma):
    """True si la diferencia es de las que se confunden al oído en español."""
    if len(escrita) == len(forma):
        distintas = [(a, b) for a, b in zip(escrita, forma) if a != b]
        return len(distintas) == 1 and frozenset(distintas[0]) in PARES_DE_SONIDO
    larga, corta = (escrita, forma) if len(escrita) > len(forma) else (forma, escrita)
    for i, c in enumerate(larga):
        if c == "h" and larga[:i] + larga[i + 1:] == corta:
            return True
    return False


def _igual_mayusculas(modelo, palabra):
    """'Crom' -> 'Chrome'; 'CROM' -> 'CHROME'; 'crom' -> 'chrome' (salvo nombres propios)."""
    if modelo.isupper() and len(modelo) > 1:
        return palabra.upper()
    if modelo[:1].isupper():
        return palabra[:1].upper() + palabra[1:]
    return palabra
