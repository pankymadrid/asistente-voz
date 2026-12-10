# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Entender: busca en el texto escuchado una orden de ordenes.ini.

Orden de búsqueda:
  1. La frase completa es igual a una frase de una orden.
  2. La frase empieza con una orden que lleva dato ("abre ...", "escribe ...").
  3. La frase contiene todas las palabras de una frase de una orden.
Si nada coincide, sugerir() busca la orden más parecida.
"""

import configparser
import difflib
import logging
import unicodedata
from dataclasses import dataclass, field

from .configuracion import ORDENES

log = logging.getLogger(__name__)

UMBRAL_SUGERENCIA = 0.6
PALABRAS_DE_RELLENO = {"el", "la", "los", "las", "mi", "mis", "un", "una", "carpeta",
                       "programa", "aplicacion", "de", "del", "me", "porfa", "por", "favor",
                       # inglés (0.2.4)
                       "the", "my", "a", "an", "folder", "program", "app", "please"}


def normalizar(texto):
    """Minúsculas, sin tildes y sin signos, para comparar fácil."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = "".join(c if c.isalnum() or c == " " else " " for c in texto)
    return " ".join(texto.split())


def limpiar_nombre(texto):
    """Quita palabras de relleno al principio y al final: 'la carpeta de música' -> 'música'."""
    palabras = texto.split()
    while palabras and normalizar(palabras[0]) in PALABRAS_DE_RELLENO:
        palabras.pop(0)
    while palabras and normalizar(palabras[-1]) in {"por", "favor", "porfa", "please"}:
        palabras.pop()
    return " ".join(palabras)


@dataclass
class Orden:
    clave: str
    frases: list
    accion: str
    nivel: int = 1
    parametro: bool = False
    importante: bool = False
    internet: bool = False
    ayuda: str = ""
    detector: bool = False  # además de sus frases, la reconoce un detector (ver DETECTORES)
    normalizadas: list = field(default_factory=list)
    exacta: bool = False    # 0.2.10: solo si se dice la frase completa ("no", "cancela", "acepta")


@dataclass
class Intencion:
    orden: Orden
    parametro: str
    texto: str


def _si(valor):
    return valor.strip().lower() in ("si", "sí", "true", "1", "yes")


def _leer_alias(seccion):
    """'a | b = destino' -> {alias normalizado: (destino, alias tal como se escribió)}."""
    tabla = {}
    for claves, destino in seccion.items():
        for alias in claves.split("|"):
            alias = alias.strip()
            if alias:
                tabla[normalizar(alias)] = (destino.strip(), alias)
    return tabla


class Entendedor:
    def __init__(self, archivo=ORDENES, nombres_usuario=None):
        self.archivo = archivo
        self.nombres_usuario = nombres_usuario or (lambda: {})
        self._marca = None
        self.ordenes = []
        self.nombres = {}
        self.carpetas = {}
        self.recargar_si_cambio()

    def recargar_si_cambio(self):
        try:
            marca = self.archivo.stat().st_mtime
        except OSError:
            log.error("No existe %s", self.archivo)
            return
        if marca == self._marca:
            return
        cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
        cp.optionxform = str
        try:
            cp.read(self.archivo, encoding="utf-8-sig")  # -sig: también si el Bloc de notas puso BOM
        except configparser.Error:
            log.exception("ordenes.ini tiene un error; sigo con las órdenes anteriores")
            return
        ordenes = []
        for seccion in cp.sections():
            if seccion in ("nombres", "carpetas"):
                continue
            s = cp[seccion]
            frases = [f.strip() for f in s.get("frases", "").split("|") if f.strip()]
            try:
                nivel = int(s.get("nivel", "1"))
            except ValueError:
                nivel = 1
            ordenes.append(Orden(
                clave=seccion,
                frases=frases,
                accion=s.get("accion", seccion).strip(),
                nivel=nivel,
                parametro=_si(s.get("parametro", "no")),
                importante=_si(s.get("importante", "no")),
                internet=_si(s.get("internet", "no")),
                ayuda=s.get("ayuda", frases[0] if frases else seccion).strip(),
                detector=_si(s.get("detector", "no")),
                normalizadas=[normalizar(f) for f in frases],
                exacta=_si(s.get("exacta", "no")),
            ))
        self.ordenes = ordenes
        self.nombres = _leer_alias(cp["nombres"]) if cp.has_section("nombres") else {}
        self.carpetas = _leer_alias(cp["carpetas"]) if cp.has_section("carpetas") else {}
        self._marca = marca
        log.info("Órdenes cargadas: %d", len(ordenes))

    def todos_los_nombres(self):
        """Nombres de ordenes.ini más los de la persona (estos mandan)."""
        tabla = dict(self.nombres)
        tabla.update(_leer_alias(self.nombres_usuario()))
        return tabla

    def entender(self, texto):
        self.recargar_si_cambio()
        n = normalizar(texto)
        if not n:
            return None
        palabras = n.split()

        # 1. Frase exacta.
        for o in self.ordenes:
            if not o.parametro and n in o.normalizadas:
                return Intencion(o, "", texto)

        # 2. Orden con dato al principio: "abre música", "escribe hola".
        mejor = None
        for o in self.ordenes:
            if not o.parametro:
                continue
            for v in o.normalizadas:
                if n.startswith(v + " ") and (mejor is None or len(v) > len(mejor[1])):
                    mejor = (o, v)
        if mejor:
            o, v = mejor
            dato = _quitar_palabras(texto, len(v.split()))
            if o.accion == "abrir":
                dato = limpiar_nombre(dato)
            if dato:
                return Intencion(o, dato, texto)

        # 2b. Preguntas libres que reconoce un detector: fechas, cuentas y agenda
        #     (versión 0.2.3). Van antes del paso 3 para que "qué día es mañana"
        #     no se confunda con "qué día es".
        for o in self.ordenes:
            if o.detector:
                detector = DETECTORES.get(o.accion)
                try:
                    if detector is not None and detector(texto):
                        return Intencion(o, "", texto)
                except Exception:
                    log.exception("Error en el detector de %s", o.accion)

        # 3. Contiene todas las palabras de alguna frase.
        mejor = None
        for o in self.ordenes:
            if o.parametro or o.exacta:
                continue
            for v in o.normalizadas:
                vp = v.split()
                if vp and all(p in palabras for p in vp):
                    if mejor is None or len(vp) > mejor[0]:
                        mejor = (len(vp), o)
        if mejor:
            return Intencion(mejor[1], "", texto)
        return None

    def vocabulario(self):
        """Palabras de las frases de las órdenes y de los nombres (0.2.8, autocorrector)."""
        self.recargar_si_cambio()
        palabras = []
        for o in self.ordenes:
            for f in o.frases:
                palabras.extend(f.split())
        for _, (_, alias) in list(self.todos_los_nombres().items()) + list(self.carpetas.items()):
            palabras.extend(alias.split())
        return palabras

    def corregir_palabras(self, texto):
        """0.2.8: cambia cada palabra con un error pequeño por la palabra de una orden más
        parecida ("qe ora es" -> "que hora es"). Devuelve el texto corregido."""
        import collections

        cuenta = collections.Counter(normalizar(p) for p in self.vocabulario() if normalizar(p))
        resultado = []
        for palabra in normalizar(texto).split():
            if palabra in cuenta or len(palabra) < 2 or palabra.isdigit():
                resultado.append(palabra)
                continue
            tope = 1 if len(palabra) <= 4 else 2
            mejor, mejor_llave = None, None
            for c, veces in cuenta.items():
                if abs(len(c) - len(palabra)) > tope:
                    continue
                d = _distancia(palabra, c, tope)
                if d > tope:
                    continue
                # Menos errores; después, los errores de sonido (una h, s/c/z, b/v...); después,
                # la misma primera letra; después, la palabra más usada.
                llave = (d, not _error_de_sonido(palabra, c), c[0] != palabra[0], -veces)
                if mejor_llave is None or llave < mejor_llave:
                    mejor, mejor_llave = c, llave
            resultado.append(mejor if mejor is not None else palabra)
        return " ".join(resultado)

    def entender_escrito(self, texto):
        """0.2.8: como entender(), pero tolera errores pequeños de lo escrito en la consola.
        Devuelve (intención o None, texto corregido o None)."""
        intencion = self.entender(texto)
        if intencion is not None:
            return intencion, None
        corregido = self.corregir_palabras(texto)
        if corregido and corregido != normalizar(texto):
            intencion = self.entender(corregido)
            if intencion is not None:
                # Si la orden lleva un dato ("abre crom"), el dato se deja como se escribió.
                if intencion.orden.parametro:
                    n_orden = len(corregido.split()) - len(normalizar(intencion.parametro).split())
                    dato = _quitar_palabras(texto, n_orden)
                    if intencion.orden.accion == "abrir":
                        dato = limpiar_nombre(dato)
                    intencion = Intencion(intencion.orden, dato or intencion.parametro, texto)
                else:
                    intencion = Intencion(intencion.orden, intencion.parametro, texto)
                return intencion, corregido
        return None, None

    def sugerir(self, texto):
        """La frase conocida más parecida a lo escuchado, o None."""
        n = normalizar(texto)
        if not n:
            return None
        candidatos = []
        for o in self.ordenes:
            if o.parametro or o.exacta:  # 0.2.10: "¿quisiste decir no?" no se sugiere
                continue
            candidatos += list(zip(o.normalizadas, o.frases))
        from .textos import t

        verbo = t("actuar.verbo_abrir")
        for alias_n, (_, alias) in list(self.todos_los_nombres().items()) + list(self.carpetas.items()):
            candidatos.append((f"{verbo} {alias_n}", f"{verbo} {alias}"))
        mejor, puntaje = None, 0.0
        for cand_n, cand in candidatos:
            p = difflib.SequenceMatcher(None, n, cand_n).ratio()
            if p > puntaje:
                mejor, puntaje = cand, p
        return mejor if puntaje >= UMBRAL_SUGERENCIA else None


def _es_fecha(texto):
    from . import fechas

    return fechas.responder(texto) is not None


def _es_cuenta(texto):
    from . import calculadora

    try:
        return calculadora.calcular(texto) is not None
    except calculadora.DivisionPorCero:
        return True


def _es_consulta_agenda(texto):
    n = normalizar(texto)
    return n.startswith(("que tengo", "tengo algo", "que hay en mi agenda", "que hay en la agenda",
                         "lee mi agenda", "lee la agenda", "mi agenda de", "agenda de",
                         "que eventos tengo", "que recordatorios tengo"))


def _es_lugar(texto):
    from . import lugares

    return lugares.es_pedido(texto)


# acción de la orden -> función que dice si el texto es para esa orden.
DETECTORES = {"fecha": _es_fecha, "calcular": _es_cuenta, "agenda_consulta": _es_consulta_agenda,
              "lugar": _es_lugar}  # 0.2.10: "ir a descargas", "muéstrame la papelera"


def _error_de_sonido(escrita, forma):
    from .autocorrector import _error_de_sonido as sonido

    return sonido(escrita, forma)


def _distancia(a, b, tope):
    from .autocorrector import distancia

    return distancia(a, b, tope)


def _quitar_palabras(texto, cuantas):
    """Quita las primeras palabras de 'texto' (sin contar signos sueltos como '¿')."""
    palabras = texto.split()
    quitadas = 0
    while palabras and quitadas < cuantas:
        if normalizar(palabras[0]):
            quitadas += 1
        palabras.pop(0)
    return " ".join(palabras).strip()
