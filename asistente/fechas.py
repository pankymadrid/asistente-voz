# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Fechas entendidas de forma general (version-0.2.3.md, "Posdata de Panky").

Entiende preguntas como:
  - qué día es mañana, a cuánto estamos el próximo martes, qué fecha es en tres días
  - qué día cae el 20 de diciembre, qué día fue el 11 de septiembre de 1973
  - cuántos días faltan para navidad, cuánto falta para el 18 de septiembre
  - cuántos días hay entre el 1 de enero y el 20 de marzo
  - cuántos años tiene alguien que nació el 3 de mayo de 1990
  - cuándo es el próximo feriado, qué feriados hay en diciembre, es feriado el 8 de diciembre
  - qué año es, qué mes es, qué semana del año es, cuántos días tiene febrero, es bisiesto

Primero usa reglas propias (sirven con lo que escribe el reconocimiento de voz,
que pone los números con palabras). Si no alcanzan, prueba con dateparser
(licencia BSD), si está instalado.

Los feriados son los nacionales de Chile, calculados con las reglas de la ley
(los que se mueven al lunes, Semana Santa y el solsticio de invierno). No
incluye feriados regionales ni elecciones.
"""

import calendar
import datetime
import logging
import re

from .numeros import palabras_a_cifras

log = logging.getLogger(__name__)

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
DIAS_N = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
MESES_N = MESES + ["setiembre"]


def numero_mes(nombre):
    if nombre == "setiembre":
        return 9
    return MESES.index(nombre) + 1


# ------------------------------------------------------------------ feriados

def pascua(anio):
    """Domingo de Pascua (algoritmo anónimo gregoriano)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = (h + l_ - 7 * m + 114) % 31 + 1
    return datetime.date(anio, mes, dia)


def solsticio_invierno(anio):
    """Día del solsticio de junio en Chile continental (hora UTC-4), fórmula de Meeus."""
    y = (anio - 2000) / 1000
    jde = 2451716.56767 + 365241.62603 * y + 0.00325 * y ** 2 + 0.00888 * y ** 3 - 0.00030 * y ** 4
    momento = datetime.datetime(2000, 1, 1, 12) + datetime.timedelta(days=jde - 2451545.0)
    return (momento - datetime.timedelta(hours=4)).date()


def _lunes_cercano(fecha):
    """Ley 19.668: si cae martes, miércoles o jueves, pasa al lunes anterior; si cae
    viernes, al lunes siguiente."""
    dia = fecha.weekday()
    if dia in (1, 2, 3):
        return fecha - datetime.timedelta(days=dia)
    if dia == 4:
        return fecha + datetime.timedelta(days=3)
    return fecha


def feriados_chile(anio):
    """Lista ordenada de (fecha, nombre) de los feriados nacionales de Chile."""
    d = datetime.date
    p = pascua(anio)
    lista = [
        (d(anio, 1, 1), "Año Nuevo"),
        (p - datetime.timedelta(days=2), "Viernes Santo"),
        (p - datetime.timedelta(days=1), "Sábado Santo"),
        (d(anio, 5, 1), "Día del Trabajo"),
        (d(anio, 5, 21), "Día de las Glorias Navales"),
        (_lunes_cercano(d(anio, 6, 29)), "San Pedro y San Pablo"),
        (d(anio, 7, 16), "Día de la Virgen del Carmen"),
        (d(anio, 8, 15), "Asunción de la Virgen"),
        (d(anio, 9, 18), "Fiestas Patrias"),
        (d(anio, 9, 19), "Día de las Glorias del Ejército"),
        (_lunes_cercano(d(anio, 10, 12)), "Encuentro de Dos Mundos"),
        (d(anio, 11, 1), "Día de Todos los Santos"),
        (d(anio, 12, 8), "Inmaculada Concepción"),
        (d(anio, 12, 25), "Navidad"),
    ]
    if anio >= 2021:
        lista.append((solsticio_invierno(anio), "Día Nacional de los Pueblos Indígenas"))
    # Iglesias Evangélicas: si cae martes pasa al viernes anterior; si cae miércoles, al viernes siguiente.
    evangelicas = d(anio, 10, 31)
    if evangelicas.weekday() == 1:
        evangelicas -= datetime.timedelta(days=4)
    elif evangelicas.weekday() == 2:
        evangelicas += datetime.timedelta(days=2)
    lista.append((evangelicas, "Día de las Iglesias Evangélicas y Protestantes"))
    # Fiestas Patrias: el 17 si es lunes, y el 20 si es viernes.
    if d(anio, 9, 17).weekday() == 0:
        lista.append((d(anio, 9, 17), "Feriado de Fiestas Patrias"))
    if d(anio, 9, 20).weekday() == 4:
        lista.append((d(anio, 9, 20), "Feriado de Fiestas Patrias"))
    return sorted(lista)


def feriado(fecha):
    """Nombre del feriado de esa fecha, o None."""
    for f, nombre in feriados_chile(fecha.year):
        if f == fecha:
            return nombre
    return None


def proximo_feriado(desde):
    for anio in (desde.year, desde.year + 1):
        for f, nombre in feriados_chile(anio):
            if f >= desde:
                return f, nombre
    return None


# ------------------------------------------------------------------ fechas con nombre

FECHAS_CON_NOMBRE = {
    "navidad": (12, 25), "nochebuena": (12, 24), "noche buena": (12, 24),
    "ano nuevo": (1, 1), "fin de ano": (12, 31), "fiestas patrias": (9, 18),
    "el dieciocho": (9, 18), "dieciocho": (9, 18),
    "dia del trabajo": (5, 1), "dia del trabajador": (5, 1), "san valentin": (2, 14),
    "dia de los enamorados": (2, 14), "halloween": (10, 31), "dia de todos los santos": (11, 1),
    "glorias navales": (5, 21), "21 de mayo": (5, 21),
}


def _sumar_meses(fecha, meses):
    total = fecha.year * 12 + fecha.month - 1 + meses
    anio, mes = divmod(total, 12)
    mes += 1
    dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
    return datetime.date(anio, mes, dia)


def _cantidad(texto):
    return 1 if texto in ("un", "una", "uno") else int(texto)


def _sumar(fecha, cantidad, unidad):
    if unidad.startswith("dia"):
        return fecha + datetime.timedelta(days=cantidad)
    if unidad.startswith("semana"):
        return fecha + datetime.timedelta(weeks=cantidad)
    if unidad.startswith("mes"):
        return _sumar_meses(fecha, cantidad)
    return _sumar_meses(fecha, 12 * cantidad)


DIA_RE = "|".join(DIAS_N)
MES_RE = "|".join(MESES_N)
CANT_RE = r"\d+|un|una|uno"
UNIDAD_RE = r"dias?|semanas?|mes|meses|anos?"


def _dia_semana(hoy, nombre, modo):
    """modo: 'proximo' (después de hoy), 'este' (hoy o después), 'pasado' (antes de hoy)."""
    objetivo = DIAS_N.index(nombre)
    diferencia = (objetivo - hoy.weekday()) % 7
    if modo == "pasado":
        return hoy - datetime.timedelta(days=(hoy.weekday() - objetivo) % 7 or 7)
    if modo == "proximo" and diferencia == 0:
        diferencia = 7
    return hoy + datetime.timedelta(days=diferencia)


def _fecha_dia_mes(hoy, dia, mes, anio, futuro):
    dia = 1 if dia == "primero" else int(dia)
    mes = numero_mes(mes) if isinstance(mes, str) and not mes.isdigit() else int(mes)
    try:
        if anio:
            return datetime.date(int(anio), mes, dia)
        fecha = datetime.date(hoy.year, mes, dia)
        if futuro is True and fecha < hoy:
            fecha = datetime.date(hoy.year + 1, mes, dia)
        elif futuro is False and fecha > hoy:
            fecha = datetime.date(hoy.year - 1, mes, dia)
        return fecha
    except ValueError:
        return None


# (expresión regular, función(m, hoy, futuro) -> fecha). Se prueban en orden.
PATRONES = [
    (r"pasado manana", lambda m, h, f: h + datetime.timedelta(days=2)),
    (r"(?:anteayer|antes de ayer|antier)", lambda m, h, f: h - datetime.timedelta(days=2)),
    (r"hoy", lambda m, h, f: h),
    (r"manana", lambda m, h, f: h + datetime.timedelta(days=1)),
    (r"ayer", lambda m, h, f: h - datetime.timedelta(days=1)),
    (rf"(?:en|dentro de) ({CANT_RE}) ({UNIDAD_RE})(?: mas)?",
     lambda m, h, f: _sumar(h, _cantidad(m.group(1)), m.group(2))),
    (rf"hace ({CANT_RE}) ({UNIDAD_RE})",
     lambda m, h, f: _sumar(h, -_cantidad(m.group(1)), m.group(2))),
    (rf"(?:el )?(?:proximo|siguiente) ({DIA_RE})", lambda m, h, f: _dia_semana(h, m.group(1), "proximo")),
    (rf"(?:el )?({DIA_RE}) (?:que viene|proximo|siguiente)",
     lambda m, h, f: _dia_semana(h, m.group(1), "proximo")),
    (rf"(?:el )?({DIA_RE}) pasado", lambda m, h, f: _dia_semana(h, m.group(1), "pasado")),
    (rf"este ({DIA_RE})", lambda m, h, f: _dia_semana(h, m.group(1), "este")),
    # "el lunes" dicho un lunes es el de la semana que viene.
    (rf"(?:el |al |para el )({DIA_RE})", lambda m, h, f: _dia_semana(h, m.group(1), "proximo")),
    (r"(?:la )?(?:proxima|siguiente) semana|(?:la )?semana que viene",
     lambda m, h, f: h + datetime.timedelta(weeks=1)),
    (r"(?:la )?semana pasada", lambda m, h, f: h - datetime.timedelta(weeks=1)),
    (r"(?:el )?(?:proximo|siguiente) mes|(?:el )?mes que viene", lambda m, h, f: _sumar_meses(h, 1)),
    (r"(?:el )?mes pasado", lambda m, h, f: _sumar_meses(h, -1)),
    (r"(?:el )?(?:proximo|siguiente) ano|(?:el )?ano que viene", lambda m, h, f: _sumar_meses(h, 12)),
    (r"(?:el )?ano pasado", lambda m, h, f: _sumar_meses(h, -12)),
    (rf"(?:el )?(?:({DIA_RE}) )?(\d{{1,2}}|primero) de ({MES_RE})(?: (?:de|del) (?:ano )?(\d{{4}}))?",
     lambda m, h, f: _fecha_dia_mes(h, m.group(2), m.group(3), m.group(4), f)),
    (r"(?:el )?(\d{1,2}|primero) de (?:este|el) mes", lambda m, h, f: _fecha_dia_mes(h, m.group(1), h.month, None, None)),
    (r"(?:el )?(\d{1,2}) (\d{1,2}) (\d{4})",
     lambda m, h, f: _fecha_dia_mes(h, m.group(1), m.group(2), m.group(3), f)),
    (r"(?:el )?(\d{1,2}|primero)", lambda m, h, f: _fecha_dia_mes(h, m.group(1), h.month, None, None)),
]
PATRONES = [(re.compile(p), funcion) for p, funcion in PATRONES]


def _fecha_con_nombre(texto, hoy, futuro):
    t = re.sub(r"^(?:el|la|los) ", "", texto)
    t = re.sub(r"^dia de ", "", t) if t.startswith("dia de navidad") else t
    for nombre, mes_dia in FECHAS_CON_NOMBRE.items():
        if mes_dia and t in (nombre, f"{nombre} de este ano"):
            return _fecha_dia_mes(hoy, mes_dia[1], mes_dia[0], None, futuro if futuro is not None else True)
    # Feriados por su nombre: "viernes santo", "san pedro y san pablo".
    for anio in (hoy.year, hoy.year + 1):
        for fecha, nombre in feriados_chile(anio):
            if t == palabras_a_cifras(nombre) and (fecha >= hoy or futuro is False):
                return fecha
    if t in ("semana santa", "pascua", "domingo de pascua", "domingo de resurreccion"):
        p = pascua(hoy.year)
        return p if p >= hoy else pascua(hoy.year + 1)
    return None


def interpretar(texto, hoy=None, futuro=True):
    """Una expresión de fecha ("el próximo martes", "veinte de diciembre") -> date, o None.

    futuro=True: si no dice el año, la próxima vez que llega esa fecha.
    futuro=False: la última vez que pasó. None: este año.
    """
    hoy = hoy or datetime.date.today()
    t = palabras_a_cifras(texto).strip()
    t = re.sub(r"^(?:para|el dia|del dia|del|de|al|a) ", "", t).strip()
    if not t:
        return None
    for patron, funcion in PATRONES:
        m = patron.fullmatch(t)
        if m:
            return funcion(m, hoy, futuro)
    fecha = _fecha_con_nombre(t, hoy, futuro)
    if fecha:
        return fecha
    return _con_dateparser(texto, hoy, futuro)


def buscar(texto, hoy=None, futuro=True):
    """Busca una expresión de fecha dentro de una frase.

    Devuelve (fecha, texto sin esa expresión) o (None, texto). El texto que
    devuelve está normalizado (sin tildes) y con los números en cifras.
    """
    hoy = hoy or datetime.date.today()
    t = palabras_a_cifras(texto)
    for patron, funcion in PATRONES[:-1]:  # "el 18" solo es muy ambiguo dentro de una frase
        m = re.search(rf"(?<![a-z0-9])(?:{patron.pattern})(?![a-z0-9])", t)
        if m:
            m2 = patron.fullmatch(m.group(0))
            fecha = funcion(m2, hoy, futuro) if m2 else None
            if fecha:
                resto = (t[:m.start()] + " " + t[m.end():]).split()
                return fecha, " ".join(resto)
    for nombre, mes_dia in FECHAS_CON_NOMBRE.items():
        if mes_dia and re.search(rf"(?<![a-z]){nombre}(?![a-z])", t):
            fecha = _fecha_dia_mes(hoy, mes_dia[1], mes_dia[0], None, futuro)
            return fecha, " ".join(re.sub(rf"(?:para |el |la )?{nombre}", " ", t).split())
    return None, t


def _con_dateparser(texto, hoy, futuro):
    try:
        import dateparser
    except ImportError:
        return None
    ajustes = {"RELATIVE_BASE": datetime.datetime.combine(hoy, datetime.time(12)),
               "PREFER_DATES_FROM": "future" if futuro else "past",
               "REQUIRE_PARTS": ["day"]}
    try:
        r = dateparser.parse(texto, languages=["es"], settings=ajustes)
    except Exception:
        log.exception("dateparser no pudo con %r", texto)
        return None
    return r.date() if r else None


# ------------------------------------------------------------------ decir fechas

def decir_fecha(fecha, hoy=None, con_dia=True):
    """'martes 8 de diciembre' (y el año si no es el actual)."""
    hoy = hoy or datetime.date.today()
    texto = f"{fecha.day} de {MESES[fecha.month - 1]}"
    if fecha.year != hoy.year:
        texto += f" de {fecha.year}"
    if con_dia:
        texto = f"{DIAS[fecha.weekday()]} {texto}"
    return texto


def _plural(n, singular, plural=None):
    return f"{n} {singular if abs(n) == 1 else (plural or singular + 's')}"


def _diferencia(desde, hasta):
    """Años, meses y días completos entre dos fechas (desde <= hasta)."""
    anios = hasta.year - desde.year - ((hasta.month, hasta.day) < (desde.month, desde.day))
    meses_total = (hasta.year - desde.year) * 12 + hasta.month - desde.month - (hasta.day < desde.day)
    return anios, meses_total


# ------------------------------------------------------------------ responder

def responder(texto, hoy=None):
    """Respuesta a una pregunta sobre fechas, o None si no es una pregunta de fechas."""
    hoy = hoy or datetime.date.today()
    t = palabras_a_cifras(texto)
    t = re.sub(r"^(?:oye |dime |me dices |me puedes decir |sabes |asistente |kuruf )+", "", t)
    t = re.sub(r" (?:por favor|porfa)$", "", t)
    try:
        for funcion in (_feriados, _faltan, _entre, _edad, _dia_de_semana, _que_fecha, _sueltas):
            r = funcion(t, hoy)
            if r:
                return r
    except Exception:
        log.exception("Error respondiendo la fecha %r", texto)
    return None


def _feriados(t, hoy):
    if "feriado" not in t:
        return None
    if re.search(r"(?:proximo|siguiente) feriado|cuando (?:es|hay|viene) (?:el |un )?feriado|"
                 r"cuando es el proximo", t):
        f, nombre = proximo_feriado(hoy + datetime.timedelta(days=1))
        inicio = f"Hoy es feriado: {feriado(hoy)}. " if feriado(hoy) else ""
        faltan = (f - hoy).days
        return (f"{inicio}El próximo feriado es {nombre}, el {decir_fecha(f, hoy)}. "
                f"{'Es mañana' if faltan == 1 else 'Faltan ' + _plural(faltan, 'día')}.")
    m = re.search(rf"feriados (?:hay |quedan )?(?:en |de |del |para )?(?:el mes de )?({MES_RE}|este mes|"
                  rf"el proximo mes|este ano|el proximo ano)(?: (?:de|del) (\d{{4}}))?", t)
    if m or re.search(r"cuantos feriados|que feriados|lista de feriados", t):
        quien = m.group(1) if m else "este ano"
        anio = int(m.group(2)) if m and m.group(2) else hoy.year
        if quien in ("este ano", "el proximo ano"):
            anio += quien == "el proximo ano"
            lista = feriados_chile(anio)
            titulo = f"en {anio}"
            if anio == hoy.year:
                lista = [x for x in lista if x[0] >= hoy]
                titulo = f"lo que queda de {anio}"
        else:
            if quien == "este mes":
                mes = hoy.month
            elif quien == "el proximo mes":
                siguiente = _sumar_meses(hoy, 1)
                mes, anio = siguiente.month, siguiente.year
            else:
                mes = numero_mes(quien)
                if not (m and m.group(2)) and mes < hoy.month:
                    anio += 1
            lista = [x for x in feriados_chile(anio) if x[0].month == mes]
            titulo = f"{MESES[mes - 1]}" + (f" de {anio}" if anio != hoy.year else "")
        if not lista:
            return f"No hay feriados nacionales en {titulo}."
        partes = [f"{nombre}, el {decir_fecha(f, hoy)}" for f, nombre in lista]
        return f"Feriados en {titulo}: " + "; ".join(partes) + "."
    m = re.search(r"(?:es|sera|fue|hay) feriado (?:el |la )?(.+)|(?:el |la )?(.+?) (?:es|sera|fue) feriado", t)
    if m:
        expr = m.group(1) or m.group(2)
        fecha = interpretar(expr, hoy, futuro=None) or interpretar(expr, hoy)
        if fecha is None:
            return None
        nombre = feriado(fecha)
        if nombre:
            return f"Sí, el {decir_fecha(fecha, hoy)} es feriado: {nombre}."
        return f"No, el {decir_fecha(fecha, hoy)} no es feriado nacional."
    return None


def _faltan(t, hoy):
    m = re.search(r"(?:cuantos dias|cuantas semanas|cuanto tiempo|cuanto) (?:me |nos )?"
                  r"(?:falta|faltan|queda|quedan) (?:para |hasta )?(?:que (?:sea|llegue) )?(.+)", t)
    if not m:
        return None
    fecha = interpretar(m.group(1), hoy)
    if fecha is None:
        return None
    dias = (fecha - hoy).days
    cuando = decir_fecha(fecha, hoy)
    if dias == 0:
        return f"Es hoy, {cuando}."
    if dias < 0:
        return f"Esa fecha ya pasó: fue hace {_plural(-dias, 'día')}, el {cuando}."
    texto = f"Faltan {_plural(dias, 'día')}" if dias != 1 else "Falta 1 día"
    if dias >= 14:
        semanas, resto = divmod(dias, 7)
        texto += f", o sea {_plural(semanas, 'semana')}" + (f" y {_plural(resto, 'día')}" if resto else "")
    return f"{texto}. Es el {cuando}."


def _entre(t, hoy):
    m = re.search(rf"(?:cuantos|cuantas|cuanto tiempo)(?: ({UNIDAD_RE}))? (?:hay|pasaron|van|han pasado|son)? ?"
                  r"(?:entre|desde) (.+?)(?: (?:y|hasta|al|a) (.+))?$", t)
    if not m:
        return None
    unidad = m.group(1) or "dias"
    a = interpretar(m.group(2), hoy, futuro=None)
    b = interpretar(m.group(3), hoy, futuro=None) if m.group(3) else hoy
    if a is None or b is None:
        return None
    desde, hasta = min(a, b), max(a, b)
    dias = (hasta - desde).days
    anios, meses = _diferencia(desde, hasta)
    if unidad.startswith("semana"):
        semanas, resto = divmod(dias, 7)
        cuanto = _plural(semanas, "semana") + (f" y {_plural(resto, 'día')}" if resto else "")
    elif unidad.startswith("mes"):
        cuanto = _plural(meses, "mes", "meses")
    elif unidad.startswith("ano"):
        cuanto = _plural(anios, "año")
    else:
        cuanto = _plural(dias, "día")
    return f"Entre el {decir_fecha(desde, hoy)} y el {decir_fecha(hasta, hoy)} hay {cuanto}."


def _edad(t, hoy):
    if not re.search(r"edad|cuantos anos|anos tiene|anos tengo|anos cumple", t):
        return None
    m = re.search(r"naci(?:o|do|da|mos|ste)? (?:el |en )?(.+?)(?: cuantos anos.*| que edad.*)?$", t)
    if not m:
        return None
    nacimiento = interpretar(m.group(1), hoy, futuro=False)
    if nacimiento is None or nacimiento > hoy:
        return None
    anios, _ = _diferencia(nacimiento, hoy)
    cumple = _fecha_dia_mes(hoy, nacimiento.day, nacimiento.month, None, True) if not (
        nacimiento.month == 2 and nacimiento.day == 29) else None
    texto = f"Quien nació el {decir_fecha(nacimiento, hoy)} tiene {_plural(anios, 'año')}."
    if cumple == hoy:
        texto += " ¡Hoy está de cumpleaños!"
    elif cumple:
        texto += f" Cumple {anios + 1} el {decir_fecha(cumple, hoy)}."
    return texto


def _dia_de_semana(t, hoy):
    m = re.search(r"(?:en )?que dia (?:de la semana )?(cae|cayo|caera|es|era|sera|fue|toca|tocara) (.+)", t)
    if not m:
        return None
    verbo, expr = m.groups()
    pasado = verbo in ("cayo", "fue", "era")
    fecha = interpretar(expr, hoy, futuro=not pasado)
    if fecha is None:
        return None
    if fecha == hoy:
        return f"Hoy es {decir_fecha(fecha, hoy)}."
    tiempo = "fue" if fecha < hoy else "es"
    relativa = RELATIVAS.get(expr.strip())
    if relativa:
        return f"{relativa} {tiempo} {decir_fecha(fecha, hoy)}."
    return f"El {decir_fecha(fecha, hoy, con_dia=False)} {tiempo} {DIAS[fecha.weekday()]}."


RELATIVAS = {"manana": "Mañana", "pasado manana": "Pasado mañana", "ayer": "Ayer",
             "anteayer": "Anteayer", "antes de ayer": "Antes de ayer"}


def _que_fecha(t, hoy):
    m = re.search(r"(?:a cuanto|a cuantos|en que fecha|que fecha|a que fecha) (?:estamos|estaremos|estuvimos|"
                  r"es|sera|fue|cae|caera|cayo|seria|queda)? ?(?:el |la )?(.*)", t)
    if not m:
        return None
    expr = m.group(1).strip()
    if expr in ("", "hoy", "estamos"):
        return f"Hoy es {decir_fecha(hoy, hoy)} de {hoy.year}."
    fecha = interpretar(expr, hoy)
    if fecha is None:
        return None
    if fecha == hoy:
        return f"Hoy es {decir_fecha(hoy, hoy)}."
    return f"Es el {decir_fecha(fecha, hoy)}."


def _sueltas(t, hoy):
    if re.fullmatch(r"(?:en )?que ano (?:es|estamos)(?: hoy)?", t):
        return f"Estamos en {hoy.year}."
    if re.fullmatch(r"(?:en )?que mes (?:es|estamos)(?: hoy)?", t):
        return f"Estamos en {MESES[hoy.month - 1]} de {hoy.year}."
    if re.search(r"que semana (?:del ano )?(?:es|estamos)|numero de (?:la )?semana|en que semana estamos", t):
        return f"Estamos en la semana {hoy.isocalendar()[1]} del año."
    if re.search(r"que dia del ano (?:es|estamos)|cuantos dias (?:le )?quedan al ano|cuanto queda del ano", t):
        numero = hoy.timetuple().tm_yday
        total = 366 if calendar.isleap(hoy.year) else 365
        return f"Hoy es el día {numero} del año. Quedan {_plural(total - numero, 'día')} para que termine."
    m = re.search(rf"cuantos dias tiene (?:el mes de |el mes |)(este mes|el proximo mes|{MES_RE})"
                  r"(?: (?:de|del) (\d{4}))?", t)
    if m:
        anio = int(m.group(2)) if m.group(2) else hoy.year
        if m.group(1) == "este mes":
            mes = hoy.month
        elif m.group(1) == "el proximo mes":
            s = _sumar_meses(hoy, 1)
            mes, anio = s.month, s.year
        else:
            mes = numero_mes(m.group(1))
        return f"{MESES[mes - 1].capitalize()} de {anio} tiene {calendar.monthrange(anio, mes)[1]} días."
    m = re.search(r"(?:el )?(?:ano )?(\d{4}|este ano|el proximo ano) (?:es|sera|fue) bisiesto|"
                  r"es bisiesto (?:el )?(?:ano )?(\d{4}|este ano|el proximo ano)", t)
    if m:
        cual = m.group(1) or m.group(2)
        anio = hoy.year if cual == "este ano" else hoy.year + 1 if cual == "el proximo ano" else int(cual)
        return f"{anio} {'sí' if calendar.isleap(anio) else 'no'} es bisiesto."
    m = re.fullmatch(r"(?:y )?(?:que dia es |que fecha es )?(pasado manana|manana|ayer|anteayer)", t)
    if m:
        fecha = interpretar(m.group(1), hoy)
        palabra = {"pasado manana": "Pasado mañana", "manana": "Mañana", "ayer": "Ayer",
                   "anteayer": "Anteayer"}[m.group(1)]
        verbo = "fue" if fecha < hoy else "es"
        return f"{palabra} {verbo} {decir_fecha(fecha, hoy)}."
    return None


# ------------------------------------------------------------------ horas (para la agenda)

HORA_RE = re.compile(
    r"(?:a las|a la|las|la) (\d{1,2})(?: (?:y |con )?(\d{1,2}|media|cuarto)| (menos cuarto))?"
    r"(?: (?:de la |en la |por la )?(manana|tarde|noche|madrugada)| (am|pm|hrs|horas|en punto))?"
    r"|(?:al |a )mediodia|(?:a la )?medianoche")


def buscar_hora(texto):
    """Busca 'a las 10', 'a las 3 y media de la tarde', 'al mediodía' en un texto
    normalizado. Devuelve (datetime.time, texto sin la hora) o (None, texto)."""
    m = HORA_RE.search(texto)
    if not m:
        return None, texto
    resto = " ".join((texto[:m.start()] + " " + texto[m.end():]).split())
    frase = m.group(0)
    if "mediodia" in frase:
        return datetime.time(12, 0), resto
    if "medianoche" in frase:
        return datetime.time(0, 0), resto
    hora = int(m.group(1))
    minutos = {"media": 30, "cuarto": 15, None: 0}.get(m.group(2), None)
    if minutos is None:
        minutos = int(m.group(2))
    momento = m.group(4)
    if momento in ("tarde", "noche") and hora < 12:
        hora += 12
    elif m.group(5) == "pm" and hora < 12:
        hora += 12
    elif momento is None and m.group(5) is None and 1 <= hora <= 7:
        hora += 12  # "a las 3": lo normal es de la tarde
    if m.group(3):  # "a las 5 menos cuarto"
        hora, minutos = (hora - 1) % 24, 45
    if hora > 23 or minutos > 59:
        return None, texto
    return datetime.time(hora, minutos), resto


def decir_hora(hora):
    """'a las 3 y media de la tarde', 'a las 10 de la mañana', 'a las 12 del día'."""
    h, m = hora.hour, hora.minute
    if (h, m) == (12, 0):
        return "a las 12 del día"
    if (h, m) == (0, 0):
        return "a medianoche"
    doce = h % 12 or 12
    inicio = "a la 1" if doce == 1 else f"a las {doce}"
    if m == 30:
        inicio += " y media"
    elif m == 15:
        inicio += " y cuarto"
    elif m:
        inicio += f" con {m}"
    if h < 5:
        momento = "de la madrugada"
    elif h < 12:
        momento = "de la mañana"
    elif h < 13:
        momento = "del día"
    elif h < 20:
        momento = "de la tarde"
    else:
        momento = "de la noche"
    return f"{inicio} {momento}"

