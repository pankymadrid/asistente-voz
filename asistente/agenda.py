# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Agenda y calendario propios del asistente (version-0.2.3.md, "Posdata de Panky").

- Funciona sin internet. Los eventos se guardan en agenda.json, en la carpeta
  de datos del usuario (%APPDATA%\\Kuruf en Windows).
- Crear: "recuérdame el martes a las 10 ir al médico", "anota en la agenda ...".
- Consultar: "qué tengo hoy", "qué tengo esta semana", "cuándo es mi próximo evento".
- Mover: "mueve ir al médico al jueves a las 11". Borrar siempre pregunta antes.
- Avisos con sonido y voz a la hora del evento (Vigilante, en nucleo.py).
- Importar y exportar archivos .ics, el formato estándar de los calendarios.

La conexión con Google Calendar, Outlook, iCloud y CalDAV está preparada en
calendarios.py.
"""

import datetime
import json
import logging
import os
import re
import threading
import uuid
from pathlib import Path

from . import fechas
from .configuracion import carpeta_datos
from .entender import normalizar

log = logging.getLogger(__name__)

HORA_POR_DEFECTO = datetime.time(9, 0)  # si no dice la hora, el aviso es a las 9
PALABRAS_INICIO = re.compile(
    r"^(?:recuerdame|recordarme|recuerda|recordatorio|anota en (?:la|mi) agenda|anotame en (?:la|mi) agenda|"
    r"agrega a (?:la|mi) agenda|agenda|anota|agendame|apunta|apuntame|pon en (?:la|mi) agenda|"
    r"crea un evento|nuevo evento|evento)(?: que| de| para)? ?")


class Evento(dict):
    """Un evento: id, titulo, inicio (ISO), todo_el_dia, avisado."""

    @property
    def inicio(self):
        return datetime.datetime.fromisoformat(self["inicio"])

    @property
    def titulo(self):
        return self.get("titulo", "")


def decir_evento(e, hoy=None, con_fecha=True):
    hoy = hoy or datetime.date.today()
    inicio = e.inicio
    partes = []
    if con_fecha:
        fecha = inicio.date()
        if fecha == hoy:
            partes.append("hoy")
        elif fecha == hoy + datetime.timedelta(days=1):
            partes.append("mañana")
        else:
            partes.append(f"el {fechas.decir_fecha(fecha, hoy)}")
    if not e.get("todo_el_dia"):
        partes.append(fechas.decir_hora(inicio.time()))
    return f"{e.titulo}, {' '.join(partes)}" if partes else e.titulo


class Agenda:
    def __init__(self, archivo=None):
        self.archivo = Path(archivo) if archivo else carpeta_datos() / "agenda.json"
        self._candado = threading.Lock()
        self.eventos = []
        self.cargar()

    # ---------------------------------------------------------- guardar
    def _marca(self):
        try:
            s = self.archivo.stat()
            return (s.st_mtime_ns, s.st_size)
        except OSError:
            return None

    def cargar_si_cambio(self):
        """0.2.10: vuelve a leer agenda.json solo si cambió (antes, cada 20 segundos)."""
        if getattr(self, "_leida", "nada") != self._marca():
            self.cargar()

    def cargar(self):
        self._leida = self._marca()
        try:
            datos = json.loads(self.archivo.read_text(encoding="utf-8"))
            self.eventos = [Evento(e) for e in datos.get("eventos", [])]
        except FileNotFoundError:
            self.eventos = []
        except (OSError, ValueError):
            log.exception("agenda.json dañado: se guarda una copia y se empieza vacía")
            try:
                os.replace(self.archivo, self.archivo.with_suffix(".danado.json"))
            except OSError:
                pass
            self.eventos = []

    def guardar(self):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo.with_suffix(".tmp")
        with self._candado:
            datos = {"version": 1, "eventos": sorted(self.eventos, key=lambda e: e["inicio"])}
            temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporal, self.archivo)

    # ---------------------------------------------------------- cambiar
    def agregar(self, titulo, inicio, todo_el_dia=False, uid=None):
        e = Evento(id=uid or uuid.uuid4().hex, titulo=titulo.strip(), inicio=inicio.isoformat(timespec="minutes"),
                   todo_el_dia=todo_el_dia, avisado=inicio <= datetime.datetime.now())
        with self._candado:
            self.eventos.append(e)
        self.guardar()
        return e

    def borrar(self, evento):
        with self._candado:
            self.eventos = [e for e in self.eventos if e["id"] != evento["id"]]
        self.guardar()

    def mover(self, evento, inicio, todo_el_dia=None):
        with self._candado:
            for e in self.eventos:
                if e["id"] == evento["id"]:
                    e["inicio"] = inicio.isoformat(timespec="minutes")
                    e["avisado"] = inicio <= datetime.datetime.now()
                    if todo_el_dia is not None:
                        e["todo_el_dia"] = todo_el_dia
        self.guardar()

    # ---------------------------------------------------------- consultar
    def entre(self, desde, hasta):
        """Eventos con inicio en [desde, hasta), ordenados."""
        return sorted((e for e in self.eventos if desde <= e.inicio < hasta), key=lambda e: e.inicio)

    def del_dia(self, fecha):
        inicio = datetime.datetime.combine(fecha, datetime.time())
        return self.entre(inicio, inicio + datetime.timedelta(days=1))

    def proximo(self, ahora=None):
        ahora = ahora or datetime.datetime.now()
        futuros = [e for e in self.eventos if e.inicio >= ahora or
                   (e.get("todo_el_dia") and e.inicio.date() == ahora.date())]
        return min(futuros, key=lambda e: e.inicio) if futuros else None

    def buscar_titulo(self, texto):
        """El evento cuyo título más se parece al texto (próximos primero), o None."""
        evento, puntaje = self.parecido(texto)
        return evento if puntaje >= 0.6 else None

    def parecido(self, texto):
        """(evento más parecido, puntaje de 0 a 1,01)."""
        import difflib

        buscado = normalizar(texto)
        if not buscado:
            return None, 0.0
        ahora = datetime.datetime.now()
        mejor, puntaje = None, 0.0
        for e in self.eventos:
            titulo = normalizar(e.titulo)
            p = 1.0 if buscado == titulo else 0.9 if buscado in titulo else \
                difflib.SequenceMatcher(None, buscado, titulo).ratio()
            if e.inicio >= ahora:
                p += 0.01  # a igual parecido, el que viene
            if p > puntaje:
                mejor, puntaje = e, p
        return mejor, puntaje

    def ultimo_creado(self):
        return self.eventos[-1] if self.eventos else None

    def pendientes_de_aviso(self, ahora=None):
        """Eventos cuya hora ya llegó y que todavía no se avisaron."""
        ahora = ahora or datetime.datetime.now()
        return [e for e in self.eventos if not e.get("avisado") and e.inicio <= ahora]

    def marcar_avisado(self, evento):
        with self._candado:
            for e in self.eventos:
                if e["id"] == evento["id"]:
                    e["avisado"] = True
        self.guardar()

    # ---------------------------------------------------------- .ics
    def exportar_ics(self, ruta):
        Path(ruta).write_text(a_ics(self.eventos), encoding="utf-8", newline="")
        return len(self.eventos)

    def importar_ics(self, ruta):
        """Agrega los eventos del archivo (sin repetir los que ya están). Devuelve cuántos agregó."""
        texto = Path(ruta).read_text(encoding="utf-8-sig", errors="replace")
        ids = {e["id"] for e in self.eventos}
        nuevos = 0
        for uid, titulo, inicio, todo_el_dia in leer_ics(texto):
            if uid in ids:
                continue
            e = Evento(id=uid, titulo=titulo, inicio=inicio.isoformat(timespec="minutes"),
                       todo_el_dia=todo_el_dia, avisado=inicio <= datetime.datetime.now())
            with self._candado:
                self.eventos.append(e)
            ids.add(uid)
            nuevos += 1
        if nuevos:
            self.guardar()
        return nuevos


# ------------------------------------------------------------------ entender frases

def interpretar_nuevo(texto, hoy=None):
    """'recuérdame el martes a las 10 ir al médico' -> (título, datetime, todo_el_dia) o None."""
    hoy = hoy or datetime.date.today()
    t = PALABRAS_INICIO.sub("", normalizar(texto))
    fecha, resto = fechas.buscar(t, hoy)
    hora, resto = fechas.buscar_hora(resto)
    if fecha is None and hora is None:
        return None
    titulo = re.sub(r"^(?:que (?:tengo que |debo )?|de |para |el |la )+", "", resto).strip()
    titulo = re.sub(r" (?:el|la|de|para|que)$", "", titulo).strip()
    if not titulo:
        return None
    if fecha is None:  # solo la hora: hoy, o mañana si esa hora ya pasó
        fecha = hoy
        if datetime.datetime.combine(hoy, hora) < datetime.datetime.now():
            fecha = hoy + datetime.timedelta(days=1)
    todo_el_dia = hora is None
    return _como_se_dijo(titulo, texto), datetime.datetime.combine(fecha, hora or HORA_POR_DEFECTO), todo_el_dia


def _como_se_dijo(titulo, texto):
    """El título se busca en el texto normalizado (sin tildes): aquí se recupera tal
    como se dijo o escribió ("ir al médico" y no "ir al medico")."""
    palabras = [p for p in re.findall(r"[\w']+", texto)]
    normales = [normalizar(p) for p in palabras]
    buscadas = titulo.split()
    for i in range(len(normales) - len(buscadas) + 1):
        if normales[i:i + len(buscadas)] == buscadas:
            return " ".join(palabras[i:i + len(buscadas)])
    return titulo


def rango_consulta(texto, hoy=None):
    """'qué tengo esta semana' -> (desde, hasta, nombre). None si no reconoce el período."""
    hoy = hoy or datetime.date.today()
    t = normalizar(texto)
    dia = datetime.timedelta(days=1)
    if "esta semana" in t:
        desde = hoy
        hasta = hoy + datetime.timedelta(days=7 - hoy.weekday())
        return desde, hasta, "esta semana"
    if re.search(r"(?:proxima|siguiente) semana|semana que viene", t):
        lunes = hoy + datetime.timedelta(days=7 - hoy.weekday())
        return lunes, lunes + datetime.timedelta(days=7), "la próxima semana"
    if "este mes" in t:
        siguiente = fechas._sumar_meses(hoy.replace(day=1), 1)
        return hoy, siguiente, "este mes"
    fecha, _ = fechas.buscar(t, hoy)
    if fecha is None and re.search(r"(?:que tengo|mi agenda|agenda)$", t):
        fecha = hoy
    if fecha is None:
        return None
    nombre = "hoy" if fecha == hoy else "mañana" if fecha == hoy + dia else f"el {fechas.decir_fecha(fecha, hoy)}"
    return fecha, fecha + dia, nombre


# ------------------------------------------------------------------ formato .ics

def _escapar(texto):
    return (texto.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\n", "\\n"))


def _desescapar(texto):
    return (texto.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
            .replace("\\;", ";").replace("\\\\", "\\"))


def _doblar(linea):
    """Las líneas de un .ics no deben pasar de 75 bytes: se cortan con un espacio al inicio."""
    datos = linea.encode("utf-8")
    if len(datos) <= 75:
        return linea
    partes, actual = [], ""
    for c in linea:
        if len((actual + c).encode("utf-8")) > (75 if not partes else 74):
            partes.append(actual)
            actual = ""
        actual += c
    partes.append(actual)
    return "\r\n ".join(partes)


def a_ics(eventos):
    sello = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Kuruf//Agenda//ES",
              "CALSCALE:GREGORIAN"]
    for e in sorted(eventos, key=lambda e: e["inicio"]):
        inicio = Evento(e).inicio
        lineas += ["BEGIN:VEVENT", f"UID:{e['id']}", f"DTSTAMP:{sello}"]
        if e.get("todo_el_dia"):
            fin = inicio.date() + datetime.timedelta(days=1)
            lineas += [f"DTSTART;VALUE=DATE:{inicio:%Y%m%d}", f"DTEND;VALUE=DATE:{fin:%Y%m%d}"]
        else:
            fin = inicio + datetime.timedelta(hours=1)
            lineas += [f"DTSTART:{inicio:%Y%m%dT%H%M%S}", f"DTEND:{fin:%Y%m%dT%H%M%S}"]
        lineas.append(f"SUMMARY:{_escapar(e.get('titulo', ''))}")
        lineas.append("END:VEVENT")
    lineas.append("END:VCALENDAR")
    return "\r\n".join(_doblar(x) for x in lineas) + "\r\n"


def _fecha_ics(valor, parametros):
    """Valor de DTSTART -> (datetime local, todo_el_dia)."""
    valor = valor.strip()
    if "VALUE=DATE" in parametros.upper() or re.fullmatch(r"\d{8}", valor):
        return datetime.datetime.strptime(valor[:8], "%Y%m%d"), True
    momento = datetime.datetime.strptime(valor[:15], "%Y%m%dT%H%M%S")
    if valor.endswith("Z"):  # en UTC: pasar a la hora local del equipo
        momento = momento.replace(tzinfo=datetime.timezone.utc).astimezone().replace(tzinfo=None)
    else:
        m = re.search(r"TZID=([^;:]+)", parametros)
        if m:
            try:
                from zoneinfo import ZoneInfo

                momento = momento.replace(tzinfo=ZoneInfo(m.group(1))).astimezone().replace(tzinfo=None)
            except Exception:
                pass  # zona desconocida: se deja la hora tal cual
    return momento, False


def leer_ics(texto):
    """Lee los VEVENT de un .ics: [(uid, título, inicio, todo_el_dia)]."""
    lineas = []
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if linea[:1] in (" ", "\t") and lineas:
            lineas[-1] += linea[1:]
        else:
            lineas.append(linea)
    eventos, actual = [], None
    for linea in lineas:
        if linea == "BEGIN:VEVENT":
            actual = {}
        elif linea == "END:VEVENT" and actual is not None:
            if "DTSTART" in actual:
                try:
                    parametros, valor = actual["DTSTART"]
                    inicio, todo = _fecha_ics(valor, parametros)
                    eventos.append((actual.get("UID", ("", uuid.uuid4().hex))[1] or uuid.uuid4().hex,
                                    _desescapar(actual.get("SUMMARY", ("", "Sin título"))[1]), inicio, todo))
                except ValueError:
                    log.warning("Evento con fecha que no entiendo: %r", actual.get("DTSTART"))
            actual = None
        elif actual is not None and ":" in linea:
            nombre, valor = linea.split(":", 1)
            clave, _, parametros = nombre.partition(";")
            actual[clave.upper()] = (parametros, valor)
    return eventos
