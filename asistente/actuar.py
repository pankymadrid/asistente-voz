# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Actuar: ejecuta cada orden y devuelve qué decir.

Cada acción recibe la intención y si ya fue confirmada, y devuelve un Resultado.
Con simular=True no se abre ni se escribe nada: solo se anota (para pruebas).
"""

import ctypes
import datetime
import difflib
import logging
import os
import re
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from . import agenda as agenda_mod
from . import atajos, calculadora, diccionario, entretencion, fechas, lectura, textos
from . import entender as entender_mod
from .acciones_028 import Acciones028
from .acciones_0210 import Acciones0210
from .acciones_nuevas import AccionesNuevas
from .entender import normalizar
from .textos import t

log = logging.getLogger(__name__)

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

# Carpetas personales de Windows (identificadores oficiales, "Known Folders").
CARPETAS_WINDOWS = {
    "Documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",
    "Desktop": "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}",
    "Downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "Music": "{4BD8D571-6D19-48D3-BE97-422220080E43}",
    "Pictures": "{33E28130-4E1E-4676-835A-98395C3BC3BB}",
    "Videos": "{18989B1D-99B5-455B-841C-AB7C74E4DDFC}",
}

PASOS_VOLUMEN = 5  # cada paso de Windows es 2 %, así que sube o baja 10 %
UMBRAL_ABRIR = 0.8
UMBRAL_SUGERIR = 0.6


@dataclass
class Resultado:
    respuesta: str = None       # lo que se dice siempre (la hora, el título...)
    confirmacion: str = None    # frase corta de "hecho" (según la forma de confirmar)
    importante: bool = False
    preguntar: str = None       # si hay que preguntar antes de hacerlo
    al_confirmar: object = None # qué hacer si la persona confirma
    sugerencia: str = None      # "¿quisiste decir...?"
    error: str = None
    salir: bool = False
    permiso: str = None         # hay que confirmar con la contraseña del equipo (motivo)
    sonido: str = None          # 0.2.8: aviso que suena antes de la respuesta (busqueda_si...)


def carpeta_windows(nombre_interno):
    """Ruta real de una carpeta personal (sirve aunque esté en OneDrive)."""
    guid_texto = CARPETAS_WINDOWS.get(nombre_interno)
    if sys.platform != "win32" or not guid_texto:
        return carpeta_linux(nombre_interno)
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

    guid = GUID()
    ctypes.oledll.ole32.CLSIDFromString(guid_texto, ctypes.byref(guid))
    ruta = ctypes.c_wchar_p()
    ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(ruta))
    try:
        return ruta.value
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ruta)


CARPETAS_XDG = {"Documents": "DOCUMENTS", "Desktop": "DESKTOP", "Downloads": "DOWNLOAD",
                "Music": "MUSIC", "Pictures": "PICTURES", "Videos": "VIDEOS"}


def carpeta_linux(nombre_interno):
    """Carpeta personal en Linux, en el idioma del sistema (xdg-user-dir), p. ej. ~/Documentos."""
    import shutil
    import subprocess

    clave = CARPETAS_XDG.get(nombre_interno)
    if clave and shutil.which("xdg-user-dir"):
        try:
            r = subprocess.run(["xdg-user-dir", clave], capture_output=True, text=True, timeout=3)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return str(Path.home() / nombre_interno)


def abrir_con_sistema(destino):
    if sys.platform == "win32":
        os.startfile(destino)
    else:
        import subprocess

        subprocess.Popen(["xdg-open", destino])


def _programas_menu_inicio():
    """{nombre normalizado: (ruta del acceso directo, nombre)} del menú Inicio."""
    carpetas = [Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")),
                Path(os.environ.get("APPDATA", ""))]
    programas = {}
    for base in carpetas:
        raiz = base / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        if not raiz.exists():
            continue
        for acceso in raiz.rglob("*.lnk"):
            nombre = acceso.stem
            n = normalizar(nombre)
            if not n or "desinstalar" in n or "uninstall" in n:
                continue
            programas.setdefault(n, (str(acceso), nombre))
    return programas


def _puntaje(buscado, candidato):
    """Qué tanto se parece un nombre a otro (0 a 1)."""
    if buscado == candidato:
        return 1.0
    sin_espacios_b, sin_espacios_c = buscado.replace(" ", ""), candidato.replace(" ", "")
    if sin_espacios_b == sin_espacios_c:
        return 0.98
    palabras_c = candidato.split()
    if all(p in palabras_c for p in buscado.split()):
        return 0.9
    return difflib.SequenceMatcher(None, sin_espacios_b, sin_espacios_c).ratio()


def _ruta_dentro_de(ruta, carpeta):
    try:
        Path(ruta).resolve().relative_to(Path(carpeta).resolve())
        return True
    except (ValueError, OSError):
        return False


PIEZAS_DE_WINDOWS = ("windll", "oledll", "winreg", "win32", "pythoncom", "comtypes", "wintypes", "_winapi",
                     "msvcrt", "startfile", "WinDLL", "WINFUNCTYPE")


def es_de_windows(error):
    """0.2.11: True si el error viene de usar algo que solo existe en Windows."""
    texto = f"{type(error).__name__} {error} {getattr(error, 'name', '') or ''}"
    return any(p in texto for p in PIEZAS_DE_WINDOWS)


def bateria_linux(carpeta="/sys/class/power_supply"):
    """0.2.11: (porcentaje o None, estado) de la batería en Linux, o None si no hay batería."""
    for bat in sorted(Path(carpeta).glob("BAT*")):
        try:
            estado = (bat / "status").read_text().strip()
        except OSError:
            estado = "Unknown"
        try:
            porcentaje = int((bat / "capacity").read_text().strip())
        except (OSError, ValueError):
            porcentaje = None
        return porcentaje, estado
    return None


def esperar_teclas_sueltas(maximo=3.0):
    """Espera a que se suelten Control, Shift, Alt y Enter antes de escribir."""
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    fin = time.time() + maximo
    while time.time() < fin:
        if not any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x10, 0x11, 0x12, 0x0D, 0x1B)):
            return
        time.sleep(0.03)


def escribir_texto(texto):
    """Escribe el texto en la ventana activa, como si se tecleara (Unicode)."""
    from ctypes import wintypes

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_size_t)]

    class _UNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _UNION)]

    KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x2, 0x4
    entradas = []
    datos = texto.encode("utf-16-le")
    for i in range(0, len(datos), 2):
        unidad = int.from_bytes(datos[i:i + 2], "little")
        for banderas in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
            e = INPUT(type=1)
            e.u.ki = KEYBDINPUT(0, unidad, banderas, 0, 0)
            entradas.append(e)
    arreglo = (INPUT * len(entradas))(*entradas)
    ctypes.windll.user32.SendInput(len(entradas), arreglo, ctypes.sizeof(INPUT))


class Acciones(Acciones0210, Acciones028, AccionesNuevas):
    def __init__(self, nucleo, simular=False):
        self.nucleo = nucleo
        self.simular = simular
        self.anotado = []          # lo que se habría hecho en modo simulación
        self._programas = None
        self._programas_hora = 0
        self.autorizado = False  # True si ya se confirmó con la contraseña del equipo
        self._recomendacion = 0       # qué parte de las recomendaciones toca leer
        self._recomendacion_hora = 0

    @property
    def config(self):
        return self.nucleo.config

    def ejecutar(self, intencion, confirmado=False, autorizado=False):
        funcion = getattr(self, "accion_" + intencion.orden.accion, None)
        if funcion is None:
            return Resultado(error=f"La orden {intencion.orden.clave} no tiene acción conocida.")
        self.autorizado = autorizado
        try:
            return funcion(intencion, confirmado)
        except (AttributeError, ImportError, OSError) as e:
            # 0.2.11: en Linux, lo que todavía usa piezas de Windows avisa con la voz en vez de fallar.
            if sys.platform != "win32" and es_de_windows(e):
                log.warning("La orden %s todavía no está en Linux: %s", intencion.orden.clave, e)
                return Resultado(respuesta=t("linux.no_disponible"))
            raise
        finally:
            self.autorizado = False

    def _hacer(self, tipo, dato, funcion):
        """Hace algo de verdad, o lo anota si es simulación."""
        log.info("HACE: %s %s", tipo, dato)
        if self.simular:
            self.anotado.append((tipo, dato))
        else:
            funcion()

    # ---------------------------------------------------------- nivel 1

    def accion_hora(self, intencion, confirmado):
        ahora = datetime.datetime.now()
        h, m = ahora.hour, ahora.minute
        if textos.actual() == "en":
            return Resultado(respuesta=f"It's {h}:{m:02d}.")
        inicio = "Es la 1" if h == 1 else f"Son las {h}"
        resto = " en punto." if m == 0 else f" con {m} minuto{'s' if m != 1 else ''}."
        return Resultado(respuesta=inicio + resto)

    def accion_dia(self, intencion, confirmado):
        hoy = datetime.date.today()
        if textos.actual() == "en":
            return Resultado(respuesta=f"Today is {DAYS[hoy.weekday()]}, {MONTHS[hoy.month - 1]} {hoy.day}, {hoy.year}.")
        return Resultado(respuesta=f"Hoy es {DIAS[hoy.weekday()]} {hoy.day} de "
                                   f"{MESES[hoy.month - 1]} de {hoy.year}.")

    # Lectura básica propia (para cuando no hay lector de pantalla): ver lectura.py.

    def accion_portapapeles(self, intencion, confirmado):
        try:
            texto = lectura.portapapeles()
        except OSError:
            return Resultado(error=t("actuar.portapapeles_error"))
        if not texto or not texto.strip():
            return Resultado(respuesta=t("actuar.sin_copiado"))
        return Resultado(respuesta=texto)

    def accion_titulo(self, intencion, confirmado):
        titulo = lectura.titulo()
        return Resultado(respuesta=titulo or t("actuar.sin_titulo"))

    def titulo_con_programa(self):
        """Control derecho + F11 (0.2.4): nombre del programa y título, por ejemplo "Brave: Gmail"."""
        programa, titulo = lectura.donde()
        if not programa and not titulo:
            return t("actuar.donde_nada")
        if not titulo or (programa and normalizar(titulo) == normalizar(programa)):
            return programa
        if not programa:
            return titulo
        return t("actuar.programa_titulo", programa=programa, titulo=titulo)

    def accion_donde(self, intencion, confirmado):
        programa, titulo = lectura.donde()
        if not programa and not titulo:
            return Resultado(respuesta=t("actuar.donde_nada"))
        if not titulo or (programa and normalizar(titulo) == normalizar(programa)):
            return Resultado(respuesta=t("actuar.donde_programa", programa=programa))
        if not programa:
            return Resultado(respuesta=t("actuar.donde_titulo", titulo=titulo))
        return Resultado(respuesta=t("actuar.donde_ambos", programa=programa, titulo=titulo))

    def accion_seleccion(self, intencion, confirmado):
        if self.simular:
            self.anotado.append(("seleccion", ""))
            return Resultado(respuesta=t("actuar.seleccion_prueba"))
        try:
            texto = lectura.seleccion()
        except lectura.EnConsola:
            return Resultado(error="En una consola no puedo leer lo marcado, porque Control más C "
                                   "corta el programa. Cópialo tú y di: lee lo copiado.")
        except OSError:
            return Resultado(error=t("actuar.seleccion_error"))
        if not texto or not texto.strip():
            return Resultado(respuesta=t("actuar.sin_marcado"))
        return Resultado(respuesta=texto)

    def accion_bateria(self, intencion, confirmado):
        if sys.platform != "win32":  # 0.2.11
            datos = bateria_linux()
            if datos is None:
                return Resultado(respuesta="Este equipo no tiene batería.")
            porcentaje, estado = datos
            partes = [f"Batería al {porcentaje} por ciento" if porcentaje is not None
                      else "No sé el porcentaje de la batería"]
            partes.append({"Charging": "cargando", "Full": "cargada y conectada a la corriente",
                           "Not charging": "conectada a la corriente"}.get(estado, "usando la batería"))
            return Resultado(respuesta=", ".join(partes) + ".")
        from ctypes import wintypes

        class ESTADO(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]

        e = ESTADO()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(e)):
            return Resultado(error="No pude leer el estado de la batería.")
        if e.BatteryFlag == 128:
            return Resultado(respuesta="Este equipo no tiene batería.")
        partes = []
        if e.BatteryLifePercent != 255:
            partes.append(f"Batería al {e.BatteryLifePercent} por ciento")
        else:
            partes.append("No sé el porcentaje de la batería")
        if e.BatteryFlag & 8:
            partes.append("cargando")
        elif e.ACLineStatus == 1:
            partes.append("conectada a la corriente")
        else:
            partes.append("usando la batería")
            if e.BatteryLifeTime != 0xFFFFFFFF:
                horas, minutos = divmod(e.BatteryLifeTime // 60, 60)
                partes.append(f"quedan unas {horas} horas y {minutos} minutos" if horas
                              else f"quedan unos {minutos} minutos")
        return Resultado(respuesta=", ".join(partes) + ".")

    def accion_repite(self, intencion, confirmado):
        return Resultado(respuesta=self.nucleo.voz.ultimo or t("actuar.nada_dicho"))

    def accion_ayuda(self, intencion, confirmado):
        tecla = textos.tecla(self.config.get("teclado", "tecla"))
        ordenes = ", ".join(o.ayuda for o in self.nucleo.entendedor.ordenes if o.nivel < 4 and o.ayuda)
        return Resultado(respuesta=t("actuar.ayuda", tecla=tecla, ordenes=ordenes))

    # ---------------------------------------------------------- nivel 2

    def _volumen(self, tecla_vk, nombre):
        def hacer():
            if sys.platform != "win32":  # 0.2.11: pactl (PipeWire o PulseAudio), 10 % por vez
                import subprocess

                cambio = f"{'+' if nombre == 'subir' else '-'}{2 * PASOS_VOLUMEN}%"
                subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", cambio], timeout=5)
                return
            for _ in range(PASOS_VOLUMEN):
                ctypes.windll.user32.keybd_event(tecla_vk, 0, 0, 0)
                ctypes.windll.user32.keybd_event(tecla_vk, 0, 2, 0)
        self._hacer("volumen", nombre, hacer)

    def accion_subir_volumen(self, intencion, confirmado):
        self._volumen(0xAF, "subir")
        return Resultado(confirmacion=t("actuar.volumen_arriba"))

    def accion_bajar_volumen(self, intencion, confirmado):
        self._volumen(0xAE, "bajar")
        return Resultado(confirmacion=t("actuar.volumen_abajo"))

    def accion_configuracion(self, intencion, confirmado):
        self._hacer("configuracion", "", self.nucleo.al_abrir_configuracion)
        return Resultado(confirmacion=t("actuar.abriendo_config"))

    def accion_salir(self, intencion, confirmado):
        return Resultado(respuesta=self.nucleo.despedida(), salir=True)

    def carpetas_personales(self):
        return [carpeta_windows(n) for n in CARPETAS_WINDOWS]

    def carpetas_permitidas(self):
        """Las personales (si ya se dio permiso con la contraseña) y las extra."""
        personales = (self.carpetas_personales()
                      if self.config.get("carpetas", "personales_autorizadas") else [])
        return personales + self.config.get("carpetas", "extra")

    def _guardar_config(self):
        if not self.simular:
            self.config.guardar()

    def programas(self):
        if self._programas is None or time.time() - self._programas_hora > 300:
            self._programas = _programas_menu_inicio() if sys.platform == "win32" else {}
            self._programas_hora = time.time()
        return self._programas

    def buscar(self, nombre):
        """Busca un nombre en nombres propios, carpetas y menú Inicio.

        Devuelve (destino, nombre bonito, tipo, puntaje) o None.
        """
        buscado = normalizar(nombre)
        candidatos = []
        for alias_n, (destino, alias) in self.nucleo.entendedor.todos_los_nombres().items():
            candidatos.append((alias_n, destino, alias, "nombre"))
        for alias_n, (interno, alias) in self.nucleo.entendedor.carpetas.items():
            candidatos.append((alias_n, interno, alias, "carpeta_personal"))
        for prog_n, (ruta, prog) in self.programas().items():
            candidatos.append((prog_n, ruta, prog, "programa"))
        mejor = None
        for cand_n, destino, bonito, tipo in candidatos:
            p = _puntaje(buscado, cand_n)
            if mejor is None or p > mejor[3]:
                mejor = (destino, bonito, tipo, p)
        return mejor

    def _nombre_principal(self, destino, bonito):
        """El primer nombre de la línea de ordenes.ini ("chrome", no "crom"), con mayúscula."""
        for _, (otro_destino, alias) in self.nucleo.entendedor.todos_los_nombres().items():
            if otro_destino == destino:
                bonito = alias
                break
        return bonito[:1].upper() + bonito[1:] if bonito.islower() else bonito

    def accion_abrir(self, intencion, confirmado):
        nombre = intencion.parametro
        lugar = self.lugar_pedido(nombre)  # 0.2.10: panel de control, papelera, configuración de sonido...
        if lugar is not None:  # (los nombres propios y las carpetas de ordenes.ini mandan)
            return self.abrir_lugar(lugar, intencion, confirmado)
        encontrado = self.buscar(nombre)
        if encontrado is None or encontrado[3] < UMBRAL_SUGERIR:
            return Resultado(error=t("actuar.no_encontre", nombre=nombre))
        destino, bonito, tipo, puntaje = encontrado
        if puntaje < UMBRAL_ABRIR:
            return Resultado(sugerencia=f"{t('actuar.verbo_abrir')} {bonito}")

        if destino == "@configuracion":
            return self.accion_configuracion(intencion, confirmado)
        if tipo == "carpeta_personal":
            destino = carpeta_windows(destino)

        es_carpeta = os.path.isdir(destino)
        if os.path.isabs(destino) and not os.path.exists(destino):
            return Resultado(error=t("actuar.no_en_equipo", nombre=bonito))

        if es_carpeta and not any(_ruta_dentro_de(destino, c) for c in self.carpetas_permitidas()):
            if any(_ruta_dentro_de(destino, c) for c in self.carpetas_personales()):
                # Carpeta personal: la primera vez se da permiso con la contraseña del equipo.
                if not self.autorizado:
                    return Resultado(permiso="Para usar tus carpetas personales necesito tu "
                                             "permiso, solo esta vez.")
                self.config.set("carpetas", "personales_autorizadas", True)
                self._guardar_config()
            else:
                if not confirmado:
                    return Resultado(
                        preguntar=f"La carpeta {bonito} no está en tus carpetas permitidas. "
                                  f"¿La abro y la agrego a las permitidas?",
                        importante=True)
                if not self.autorizado:
                    return Resultado(permiso=f"Para agregar la carpeta {bonito} a las permitidas "
                                             "necesito tu permiso.")
                extra = self.config.get("carpetas", "extra")
                extra.append(destino)
                self.config.set("carpetas", "extra", extra)
                self._guardar_config()

        self._hacer("abrir", destino, lambda: abrir_con_sistema(destino))
        self.nucleo.contexto["ultimo_abierto"] = self._nombre_principal(destino, bonito)  # 0.2.8
        return Resultado(confirmacion=t("actuar.abriendo", nombre=bonito))

    # ---------------------------------------------------------- nuevas en 0.2.3

    def accion_fecha(self, intencion, confirmado):
        respuesta = fechas.responder(intencion.texto)
        if respuesta is None:
            return Resultado(error="No entendí la fecha. Prueba, por ejemplo: qué día cae el 20 de diciembre.")
        return Resultado(respuesta=respuesta)

    def accion_calcular(self, intencion, confirmado):
        respuesta = calculadora.responder(intencion.texto)
        if respuesta is None:
            return Resultado(error="No entendí la cuenta. Prueba, por ejemplo: cuánto es 25 por 4.")
        return Resultado(respuesta=respuesta)

    # Agenda.

    @property
    def agenda(self):
        return self.nucleo.agenda

    def accion_agenda_nueva(self, intencion, confirmado):
        nuevo = agenda_mod.interpretar_nuevo(intencion.texto)
        if nuevo is None:
            # "agenda de mañana" no es para anotar, es para consultar.
            if entender_mod._es_consulta_agenda(intencion.texto) or \
                    normalizar(intencion.parametro).startswith(("de ", "para ")):
                consulta = agenda_mod.rango_consulta(intencion.texto)
                if consulta:
                    return self._leer_agenda(consulta)
            return Resultado(error="No entendí qué anotar o cuándo. Prueba, por ejemplo: "
                                   "recuérdame el martes a las 10 ir al médico.")
        titulo, inicio, todo_el_dia = nuevo
        evento = None

        def hacer():
            nonlocal evento
            evento = self.agenda.agregar(titulo, inicio, todo_el_dia)

        self._hacer("agenda_nueva", f"{titulo} {inicio:%Y-%m-%d %H:%M}", hacer)
        descripcion = agenda_mod.decir_evento(evento) if evento else titulo
        extra = " Te aviso a las 9 de la mañana de ese día." if todo_el_dia else ""
        return Resultado(respuesta=f"Anoté: {descripcion}.{extra} Si quedó mal, di: borra el último evento.")

    def _leer_agenda(self, consulta):
        desde, hasta, nombre = consulta
        eventos = self.agenda.entre(datetime.datetime.combine(desde, datetime.time()),
                                    datetime.datetime.combine(hasta, datetime.time()))
        if not eventos:
            return Resultado(respuesta=f"No tienes nada anotado para {nombre}.")
        un_dia = (hasta - desde).days == 1
        partes = [agenda_mod.decir_evento(e, con_fecha=not un_dia) for e in eventos]
        cuantos = "un evento" if len(eventos) == 1 else f"{len(eventos)} eventos"
        return Resultado(respuesta=f"Para {nombre} tienes {cuantos}: " + "; ".join(partes) + ".")

    def accion_agenda_consulta(self, intencion, confirmado):
        consulta = agenda_mod.rango_consulta(intencion.texto)
        if consulta is None:
            hoy = datetime.date.today()
            consulta = (hoy, hoy + datetime.timedelta(days=1), "hoy")
        return self._leer_agenda(consulta)

    def accion_agenda_proximo(self, intencion, confirmado):
        e = self.agenda.proximo()
        if e is None:
            return Resultado(respuesta="No tienes eventos próximos en la agenda.")
        return Resultado(respuesta=f"Tu próximo evento: {agenda_mod.decir_evento(e)}.")

    def accion_agenda_mover(self, intencion, confirmado):
        # "ir al médico al jueves a las 11": el nombre del evento y la nueva fecha se
        # separan en algún "al", "para" o "a". Se prueba cada corte y se elige el que
        # deja el nombre más parecido a un evento y una fecha u hora que se entiende.
        trozos = normalizar(intencion.parametro).split()
        mejor = None
        for i, palabra in enumerate(trozos):
            if palabra not in ("al", "para", "a") or i == 0:
                continue
            nombre, cuando = " ".join(trozos[:i]), " ".join(trozos[i:])
            evento, puntaje = self.agenda.parecido(nombre)
            if evento is None or puntaje < 0.6:
                continue
            fecha, resto = fechas.buscar(cuando)
            hora, _ = fechas.buscar_hora(resto if fecha else cuando)
            if (fecha or hora) and (mejor is None or puntaje > mejor[0]):
                mejor = (puntaje, evento, fecha, hora)
        if mejor is None:
            if not self.agenda.eventos:
                return Resultado(error="Tu agenda está vacía.")
            return Resultado(error="No entendí qué evento ni para cuándo. Di, por ejemplo: "
                                   "mueve ir al médico al jueves a las 11.")
        _, evento, fecha, hora = mejor
        anterior = evento.inicio
        nueva_fecha = fecha or anterior.date()
        nueva_hora = hora or anterior.time()
        inicio = datetime.datetime.combine(nueva_fecha, nueva_hora)
        todo_el_dia = evento.get("todo_el_dia") and hora is None
        self._hacer("agenda_mover", f"{evento.titulo} {inicio:%Y-%m-%d %H:%M}",
                    lambda: self.agenda.mover(evento, inicio, todo_el_dia))
        movido = agenda_mod.Evento(evento, inicio=inicio.isoformat(timespec="minutes"), todo_el_dia=todo_el_dia)
        return Resultado(respuesta=f"Listo, lo cambié: {agenda_mod.decir_evento(movido)}.")

    def _evento_a_borrar(self, intencion):
        if intencion.orden.accion == "agenda_borrar_ultimo":
            return self.agenda.ultimo_creado()
        return self.agenda.buscar_titulo(intencion.parametro)

    def pregunta_agenda_borrar(self, intencion):
        e = self._evento_a_borrar(intencion)
        if e is None:
            return None  # no hay qué borrar: accion_agenda_borrar avisa sin preguntar
        return f"¿Borro de la agenda: {agenda_mod.decir_evento(e)}?"

    pregunta_agenda_borrar_ultimo = pregunta_agenda_borrar

    def accion_agenda_borrar(self, intencion, confirmado):
        e = self._evento_a_borrar(intencion)
        if e is None:
            return Resultado(error="No encontré ese evento en tu agenda.")
        self._hacer("agenda_borrar", e.titulo, lambda: self.agenda.borrar(e))
        return Resultado(confirmacion=f"Borré: {e.titulo}.", importante=True)

    accion_agenda_borrar_ultimo = accion_agenda_borrar

    def accion_agenda_exportar(self, intencion, confirmado):
        carpeta = Path(carpeta_windows("Documents")) / "Kuruf"
        ruta = carpeta / "agenda.ics"

        def hacer():
            carpeta.mkdir(parents=True, exist_ok=True)
            self.agenda.exportar_ics(ruta)

        self._hacer("agenda_exportar", str(ruta), hacer)
        return Resultado(confirmacion=f"Guardé la agenda en Documentos, carpeta Kuruf, archivo "
                                      f"agenda punto ics, con {len(self.agenda.eventos)} eventos.",
                         importante=True)

    # Diccionario.

    def puede_sin_internet(self, orden):
        """Algunas órdenes con internet funcionan sin él si está la versión completa."""
        return orden.accion == "diccionario" and diccionario.diccionario_local() is not None

    def accion_diccionario(self, intencion, confirmado):
        palabra = diccionario.limpiar_palabra(intencion.parametro)
        if not palabra:
            return Resultado(error="¿Qué palabra busco? Di, por ejemplo: qué significa zapallo.")
        if self.simular:
            self.anotado.append(("diccionario", palabra))
            return Resultado(respuesta=f"En modo de prueba no busco {palabra} en el diccionario.")
        try:
            return Resultado(respuesta=diccionario.responder(palabra))
        except diccionario.SinConexion:
            return Resultado(error="No pude conectarme con el diccionario de internet. Inténtalo más tarde.")

    # Entretención.

    @property
    def entretencion(self):
        return self.nucleo.entretencion

    def accion_chiste(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.chiste())

    def accion_chiste_negro(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.chiste(negro=True))

    def accion_manifiesto(self, intencion, confirmado):
        return Resultado(respuesta=entretencion.leer_manifiesto())

    def accion_receta(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.receta_nueva())

    def accion_ingredientes(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.ingredientes())

    def accion_paso(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.siguiente_paso())

    def accion_repite_paso(self, intencion, confirmado):
        return Resultado(respuesta=self.entretencion.repetir_paso())

    def accion_cantar(self, intencion, confirmado):
        frase, audio = self.entretencion.cantar()
        if audio is not None:
            # Primero habla, después suena el audio (para que no se pisen).
            def tocar():
                self.nucleo.sonidos.tocar_archivo(audio)
            self._hacer("cantar", audio.name, lambda: threading.Timer(2.5, tocar).start())
        return Resultado(respuesta=frase)

    def accion_musica(self, intencion, confirmado):
        return Resultado(respuesta=entretencion.MENCION_MUSICA + " Y si me pides que cante, te advierto que "
                                                                 "no soy muy bueno.")

    # Atajos, consola y ayuda.

    def recomendaciones(self):
        """Control derecho + R: un resumen corto; cada vez que se aprieta otra vez, lee más."""
        ahora = time.time()
        if ahora - self._recomendacion_hora > 90:
            self._recomendacion = 0
        self._recomendacion_hora = ahora
        tecla = textos.tecla(self.config.get("teclado", "tecla"))
        otra_vez = atajos.combinacion(self.config, "recomendaciones", tecla) or tecla
        consola = atajos.combinacion(self.config, "consola", tecla) or t("actuar.di_consola")
        tutorial = atajos.combinacion(self.config, "tutorial", tecla) or t("actuar.di_tutorial")
        dictar = atajos.combinacion(self.config, "dictar", tecla)
        paginas = [
            t("actuar.recomendaciones_1", tecla=tecla, atajos="; ".join(atajos.describir(self.config, tecla)),
              otra_vez=otra_vez, tutorial=tutorial)
            + (" " + t("actuar.recomendaciones_dictar", dictar=dictar) if dictar else ""),
            t("actuar.ordenes") + " " + ", ".join(o.ayuda for o in self.nucleo.entendedor.ordenes
                                               if o.nivel < 4 and o.ayuda) + ".",
            self._recomendaciones_028(tecla),  # 0.2.8
            self.recomendaciones_029(tecla),  # 0.2.9
            self.recomendaciones_0210(tecla),  # 0.2.10
            t("actuar.recomendaciones_3", consola=consola),
        ]
        texto = paginas[self._recomendacion % len(paginas)]
        self._recomendacion += 1
        return texto

    def _recomendaciones_028(self, tecla):
        """0.2.8: última acción, releer el dictado, consola, autocorrector, sonidos y actualizaciones."""
        from . import lectores

        ultimo = atajos.combinacion(self.config, "ultimo", tecla) or t("actuar.di_ultimo")
        if lectores.lector_activo():
            releer = t("ayuda.releer_nvda")
        else:
            releer = t("ayuda.releer_sin_lector",
                       atajo=atajos.combinacion(self.config, "leer_dictado", tecla) or tecla)
        sugerencias = atajos.combinacion(self.config, "sugerencias", tecla) or tecla
        return t("ayuda.novedades_028", ultimo=ultimo, releer=releer, sugerencias=sugerencias)

    def recomendaciones_029(self, tecla):
        """0.2.9: cambio rápido de micrófono y de salida, ventanas al frente y administrador."""
        microfono = atajos.combinacion(self.config, "microfono", tecla) or tecla
        salida = atajos.combinacion(self.config, "salida", tecla) or tecla
        return t("ayuda.novedades_029", microfono=microfono, salida=salida,
                 administrador=t("ayuda.administrador"))

    def recomendaciones_0210(self, tecla):
        """0.2.10: micrófono general, bajar el volumen, lugares, diálogos y modo liviano."""
        microfono = atajos.combinacion(self.config, "microfono", tecla) or tecla
        return t("ayuda.novedades_0210", microfono=microfono, fijo=t("ayuda.microfono_fijo"), tecla=tecla)

    def accion_recomendaciones(self, intencion, confirmado):
        self._recomendacion = 0
        self._recomendacion_hora = 0
        return Resultado(respuesta=self.recomendaciones())

    def accion_consola(self, intencion, confirmado):
        self._hacer("consola", "", self.nucleo.al_abrir_consola)
        return Resultado()

    def accion_ayuda_contacto(self, intencion, confirmado):
        self._hacer("ayuda_contacto", "", self.nucleo.al_abrir_ayuda)
        return Resultado(confirmacion=t("actuar.abriendo_ayuda"))

    def accion_tutorial(self, intencion, confirmado):
        self._hacer("tutorial", "", self.nucleo.al_abrir_tutorial)
        return Resultado()

    def accion_nombre(self, intencion, confirmado):
        """Nuevo en 0.2.5: "cómo te llamas" / "quién eres"."""
        return Resultado(respuesta=t("actuar.nombre"))

    # ---------------------------------------------------------- nivel 3

    def pregunta_escribir(self, intencion):
        return f"Voy a escribir: {intencion.parametro}."

    def accion_escribir(self, intencion, confirmado):
        texto = intencion.parametro

        def hacer():
            esperar_teclas_sueltas()
            escribir_texto(texto)

        self._hacer("escribir", texto, hacer)
        return Resultado(confirmacion="Escrito.", importante=True)
