# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Configuración: lee y guarda config.ini con valores por defecto declarados.

Idea tomada de NVDA (config/configSpec.py): cada ajuste tiene tipo y valor por
defecto; si el archivo tiene un valor malo, se usa el valor por defecto.
"""

import configparser
import logging
import os
import shutil
import sys
import threading
from pathlib import Path

from . import atajos as _atajos
from . import proveedores_ia as _ia
from . import servicios as _servicios

log = logging.getLogger(__name__)

def _carpeta_proyecto():
    """Carpeta del programa: la del código o, si está instalado, la del .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


PROYECTO = _carpeta_proyecto()
MODELO = PROYECTO / "modelos" / "vosk-model-small-es-0.42"
ORDENES = PROYECTO / "ordenes.ini"
DLL_NVDA = PROYECTO / "lib" / "nvdaControllerClient.dll"
ARCHIVO_PROYECTO = PROYECTO / "proyecto.ini"

# Nuevo en 0.2.4: idioma del asistente. Cada idioma tiene su modelo de Vosk y su
# archivo de órdenes; los textos de las ventanas van en textos_es.ini y textos_en.ini.
IDIOMAS = {"es": "Español", "en": "English"}
MODELOS = {"es": "vosk-model-small-es-0.42", "en": "vosk-model-small-en-us-0.15"}
ARCHIVOS_ORDENES = {"es": "ordenes.ini", "en": "ordenes_en.ini"}


def modelo_para(idioma):
    """Carpeta del modelo de voz del idioma; si no está, la del español."""
    ruta = PROYECTO / "modelos" / MODELOS.get(idioma, MODELOS["es"])
    return ruta if ruta.exists() else PROYECTO / "modelos" / MODELOS["es"]


def ordenes_para(idioma):
    """Archivo de órdenes del idioma; si no está, el del español."""
    ruta = PROYECTO / ARCHIVOS_ORDENES.get(idioma, "ordenes.ini")
    return ruta if ruta.exists() else PROYECTO / "ordenes.ini"


def es_portable():
    """Versión portable (pendrive): hay un archivo portable.ini junto al programa.

    En ese modo los datos van en la carpeta "datos" junto al programa y no se
    escribe nada en el computador (ni en %APPDATA% ni en el registro)."""
    return (PROYECTO / "portable.ini").exists()


def enlace(nombre):
    """Dirección web guardada en proyecto.ini (sección [enlaces]), o "" si no hay.

    Es el único lugar donde se escriben las direcciones del proyecto, por
    ejemplo la página de donaciones, que todavía no existe.
    """
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read(ARCHIVO_PROYECTO, encoding="utf-8")
    except configparser.Error:
        log.exception("proyecto.ini dañado")
        return ""
    return cp.get("enlaces", nombre, fallback="").strip()


def _carpeta_usuario(nombre_windows, nombre_linux):
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / nombre_windows
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / nombre_linux


def carpeta_datos():
    """Carpeta donde se guardan la configuración, el registro y los sonidos.

    Desde 0.2.5 (nombre provisorio Kuruf): %APPDATA%\\Kuruf en Windows y
    ~/.config/kuruf en Linux. Antes era AsistenteVoz y asistente-voz."""
    if os.environ.get("ASISTENTE_DATOS"):
        return Path(os.environ["ASISTENTE_DATOS"])
    if es_portable():
        return PROYECTO / "datos"
    return _carpeta_usuario("Kuruf", "kuruf")


def carpeta_datos_vieja():
    """Carpeta de datos de las versiones 0.2.4 y anteriores (antes de llamarse Kuruf)."""
    return _carpeta_usuario("AsistenteVoz", "asistente-voz")


MARCA_MIGRACION = "migrado-desde-AsistenteVoz.txt"


def migrar_datos_viejos(nueva=None, vieja=None):
    """Nuevo en 0.2.5: al primer inicio con el nombre Kuruf, copia los datos de la
    carpeta vieja (AsistenteVoz) a la nueva (Kuruf). No borra la carpeta vieja.

    Se copia una sola vez: deja la marca migrado-desde-AsistenteVoz.txt. No pisa
    archivos que ya estén en la carpeta nueva (por ejemplo, instalacion.txt e
    idioma.txt que acaba de dejar el instalador). Devuelve cuántos archivos copió,
    o None si no había nada que migrar."""
    if nueva is None:
        if os.environ.get("ASISTENTE_DATOS") or es_portable():
            return None
        nueva = carpeta_datos()
    vieja = Path(vieja) if vieja is not None else carpeta_datos_vieja()
    nueva = Path(nueva)
    if not vieja.is_dir() or vieja.resolve() == nueva.resolve():
        return None
    if (nueva / MARCA_MIGRACION).exists() or (nueva / "config.ini").exists():
        return None
    copiados = 0
    for origen in sorted(vieja.rglob("*")):
        if not origen.is_file():
            continue
        destino = nueva / origen.relative_to(vieja)
        if destino.exists():
            continue
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origen, destino)
            copiados += 1
        except OSError:
            log.exception("No se pudo copiar %s", origen)
    nueva.mkdir(parents=True, exist_ok=True)
    (nueva / MARCA_MIGRACION).write_text(
        f"Kuruf copió aquí {copiados} archivos de la carpeta anterior:\n{vieja}\n"
        "La carpeta anterior no se borró. Se puede borrar a mano cuando se quiera.\n",
        encoding="utf-8-sig")
    return copiados


# Opciones posibles de cada ajuste: valor guardado -> texto que ve la persona.
TECLAS = {
    "control_derecho": "Control derecho",
    "control_izquierdo": "Control izquierdo",
}
DOBLE_TOQUE = {"rapido": 300, "normal": 450, "lento": 650}
DOBLE_TOQUE_TEXTO = {
    "rapido": "Rápido (300 milisegundos)",
    "normal": "Normal (450 milisegundos)",
    "lento": "Lento (650 milisegundos)",
}
MOTORES = {
    "auto": "Por el lector de pantalla (NVDA u Orca); si no está, voz del sistema",
    "propia": "Siempre con voz propia (la voz del sistema elegida en opciones avanzadas)",
}
BANCOS = {
    "chasquidos": "Chasquidos de dedos",
    "identificables": "Sonidos identificables de Kuruf (uno distinto para cada aviso)",
    "suave": "Pitidos suaves",
    "claro": "Pitidos claros",
    "ninguno": "Sin sonidos",
}
CANTIDAD_CHASQUIDOS = {
    "0": "Ninguno",
    "1": "Un chasquido",
    "2": "Dos chasquidos",
    "3": "Tres chasquidos",
}
# Cuántos chasquidos suena cada aviso por defecto (ver sonidos.py).
CHASQUIDOS_POR_DEFECTO = {
    "empezar": "1", "terminar": "0", "ok": "1", "importante": "2",
    "pregunta": "2", "error": "3", "cancelar": "3",
}
# Servicios de IA: la lista completa está en proveedores_ia.py (nuevo en 0.2.3).
PROVEEDORES_IA = _ia.opciones()
CALENDARIOS = {
    "ninguno": "Solo la agenda del asistente (sin conectar)",
    "google": "Google Calendar",
    "outlook": "Microsoft Outlook, Microsoft 365 u Outlook.com",
    "icloud": "Apple iCloud Calendar",
    "caldav": "Otro calendario CalDAV (por ejemplo Nextcloud)",
    "ics": "Una dirección .ics (solo lectura)",
}
AVISO_AGENDA = {
    "0": "A la hora del evento",
    "5": "5 minutos antes",
    "10": "10 minutos antes",
    "15": "15 minutos antes",
    "30": "30 minutos antes",
    "60": "1 hora antes",
}
INSTALACION = {
    "liviana": "Liviana (recomendada): busca en internet",
    "completa": "Completa: con diccionario sin internet",
}
CONFIRMACION = {
    "mixta": "Sonido para lo simple y frase para lo importante",
    "sonido": "Solo sonido",
    "frase": "Solo frase",
    "ambos": "Sonido y frase",
}
COLORES = {
    "kuruf": "Kuruf para baja visión: fondo morado oscuro, letras blancas y foco amarillo (recomendado)",
    "sistema": "Los mismos colores de Windows",
    "normal": "Normales (fondo claro y letras oscuras)",
    "oscuro": "Oscuros con letras blancas",
    "alto_contraste": "Alto contraste (fondo negro, letras blancas y amarillas)",
}
TIPO_EQUIPO = {
    "": "Sin elegir todavía",
    "personal": "Personal: lo uso solo yo",
    "compartido": "Compartido: lo usan varias personas",
}
USO = {
    "": "Sin elegir",
    "personal": "Uso personal",
    "empresa": "Institución o empresa",
}
# Nuevo en 0.2.6: buscador para "busca en internet".
BUSCADORES = {
    "google": "Google",
    "duckduckgo": "DuckDuckGo",
    "bing": "Bing",
    "youtube": "YouTube",
    "wikipedia": "Wikipedia",
}

# Nuevo en 0.2.8.
TAMANOS_LETRA = {"24": "Grande (24 puntos, recomendada)", "28": "Más grande (28 puntos)",
                 "32": "Muy grande (32 puntos)", "18": "Mediana (18 puntos)",
                 "normal": "La de Windows"}
ECO_PALABRAS = {"auto": "Sí, salvo que NVDA ya las diga (Decir palabras escritas)",
                "siempre": "Siempre", "nunca": "Nunca"}
# Nuevo en 0.2.10: cuánto bajan los demás programas mientras Kuruf escucha.
ATENUAR_PORCENTAJE = {"10": "Al 10 % de su volumen", "20": "Al 20 % de su volumen (recomendado)",
                      "30": "Al 30 % de su volumen", "40": "Al 40 % de su volumen",
                      "50": "A la mitad de su volumen"}

# (sección, clave): (tipo, valor por defecto, opciones o rango)
ESQUEMA = {
    ("general", "iniciar_al_encender"): ("bool", False, None),
    ("teclado", "tecla"): ("opcion", "control_derecho", TECLAS),
    ("teclado", "doble_toque"): ("opcion", "normal", DOBLE_TOQUE),
    ("microfono", "nombre"): ("texto", "", None),
    ("voz", "motor"): ("opcion", "auto", MOTORES),
    ("voz", "voz_propia"): ("texto", "", None),
    ("voz", "velocidad"): ("entero", 0, (-10, 10)),
    ("sonidos", "banco"): ("opcion", "chasquidos", BANCOS),
    **{("sonidos", f"chasquidos_{aviso}"): ("opcion", cantidad, CANTIDAD_CHASQUIDOS)
       for aviso, cantidad in CHASQUIDOS_POR_DEFECTO.items()},
    ("ia", "proveedor"): ("opcion", "ninguna", PROVEEDORES_IA),
    ("ia", "clave"): ("texto", "", None),
    ("ordenes", "confirmacion"): ("opcion", "mixta", CONFIRMACION),
    ("carpetas", "extra"): ("lista", [], None),
    # Nuevo en 0.2.1 (instalador-y-primer-inicio.md y pendientes de version-0.2.md).
    ("carpetas", "personales_autorizadas"): ("bool", False, None),
    ("microfono", "aviso_hablado"): ("bool", True, None),
    ("microfono", "tono"): ("bool", False, None),
    ("general", "colores"): ("opcion", "kuruf", COLORES),  # 0.2.8: de fábrica, para baja visión
    ("perfil", "tipo_equipo"): ("opcion", "", TIPO_EQUIPO),
    ("perfil", "nombre"): ("texto", "", None),
    ("donaciones", "instalado"): ("texto", "", None),
    ("donaciones", "ultimo_pedido"): ("texto", "", None),
    ("donaciones", "ya_dono"): ("bool", False, None),
    ("donaciones", "codigo"): ("texto", "", None),
    ("donaciones", "agradecimiento_anio"): ("entero", 0, (0, 1000)),
    ("registro", "nombre"): ("texto", "", None),
    ("registro", "correo"): ("texto", "", None),
    ("registro", "uso"): ("opcion", "", USO),
    # Nuevo en 0.2.3 (version-0.2.3.md).
    ("general", "saludo"): ("bool", True, None),
    ("general", "despedidas"): ("bool", True, None),
    **{("atajos", nombre): ("opcion", defecto, _atajos.OPCIONES)
       for nombre, (_, defecto) in _atajos.ATAJOS.items()},
    ("ia", "modelo"): ("texto", "", None),
    ("ia", "direccion"): ("texto", "", None),
    ("calendario", "proveedor"): ("opcion", "google", CALENDARIOS),
    ("calendario", "cuenta"): ("texto", "", None),
    ("calendario", "direccion"): ("texto", "", None),
    ("agenda", "aviso_minutos"): ("opcion", "0", AVISO_AGENDA),
    ("diccionario", "instalacion"): ("opcion", "liviana", INSTALACION),
    # Nuevo en 0.2.4 (version-0.2.4.md).
    ("general", "idioma"): ("opcion", "es", IDIOMAS),
    ("tutorial", "mostrar_al_iniciar"): ("bool", True, None),
    # Nuevo en 0.2.6 (version-0.2.6.md).
    ("dictado", "sin_confirmar"): ("bool", False, None),
    ("internet", "buscador"): ("opcion", "google", BUSCADORES),
    # Configuración avanzada: conexiones a servicios de información, todas apagadas.
    **{("conexiones", f"{clave}_activa"): ("bool", False, None) for clave in _servicios.SERVICIOS},
    **{("conexiones", f"{clave}_{campo}"): ("texto", "", None)
       for clave, s in _servicios.SERVICIOS.items() for campo, _ in s.campos},
    # Nuevo en 0.2.8 (version-0.2.8.md).
    ("general", "tamano_letra"): ("opcion", "24", TAMANOS_LETRA),
    ("general", "decir_descripciones"): ("bool", True, None),
    ("general", "diseno_028"): ("bool", False, None),  # ya se pasó al diseño de 0.2.8
    ("consola", "mantener_abierta"): ("bool", False, None),
    ("consola", "eco_palabras"): ("opcion", "auto", ECO_PALABRAS),
    ("consola", "autocorrector"): ("bool", True, None),
    ("sonidos", "identificables"): ("bool", True, None),
    ("actualizaciones", "automaticas"): ("bool", False, None),
    ("actualizaciones", "prueba"): ("bool", False, None),
    ("actualizaciones", "ultima_revision"): ("texto", "", None),
    ("actualizaciones", "aviso_version"): ("texto", "", None),
    # Nuevo en 0.2.10 (version-0.2.10.md).
    ("sonido", "atenuar"): ("bool", True, None),
    ("sonido", "atenuar_porcentaje"): ("opcion", "20", ATENUAR_PORCENTAJE),
    ("rendimiento", "liviano"): ("bool", False, None),
    ("rendimiento", "mantener_reconocimiento"): ("bool", False, None),
}

VERDADERO = ("si", "sí", "true", "1", "yes")
FALSO = ("no", "false", "0")


class Configuracion:
    def __init__(self, archivo=None):
        self.archivo = Path(archivo) if archivo else carpeta_datos() / "config.ini"
        self._cp = self._nuevo_parser()
        self._candado = threading.Lock()
        self.cargar()

    @staticmethod
    def _nuevo_parser():
        cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
        cp.optionxform = str
        return cp

    def cargar(self):
        cp = self._nuevo_parser()
        if self.archivo.exists():
            try:
                cp.read(self.archivo, encoding="utf-8-sig")  # -sig: también si el Bloc de notas puso BOM
            except configparser.Error:
                log.exception("config.ini dañado; se usan valores por defecto")
                cp = self._nuevo_parser()
        self._cp = cp

    def get(self, seccion, clave):
        tipo, defecto, extra = ESQUEMA[(seccion, clave)]
        with self._candado:
            crudo = self._cp.get(seccion, clave, fallback=None)
        if crudo is None:
            return list(defecto) if tipo == "lista" else defecto
        crudo = crudo.strip()
        if tipo == "bool":
            if crudo.lower() in VERDADERO:
                return True
            if crudo.lower() in FALSO:
                return False
            return defecto
        if tipo == "entero":
            try:
                n = int(crudo)
            except ValueError:
                return defecto
            return n if extra[0] <= n <= extra[1] else defecto
        if tipo == "opcion":
            return crudo if crudo in extra else defecto
        if tipo == "lista":
            return [p.strip() for p in crudo.split("|") if p.strip()]
        return crudo

    def set(self, seccion, clave, valor):
        tipo = ESQUEMA[(seccion, clave)][0]
        if tipo == "bool":
            texto = "si" if valor else "no"
        elif tipo == "lista":
            texto = " | ".join(valor)
        else:
            texto = str(valor)
        with self._candado:
            if not self._cp.has_section(seccion):
                self._cp.add_section(seccion)
            self._cp.set(seccion, clave, texto)

    def borrar_seccion(self, seccion):
        with self._candado:
            self._cp.remove_section(seccion)

    def nombres(self):
        """Nombres propios de la persona: 'alias1 | alias2' -> ruta."""
        with self._candado:
            if not self._cp.has_section("nombres"):
                return {}
            return dict(self._cp.items("nombres"))

    def set_nombres(self, nombres):
        with self._candado:
            self._cp.remove_section("nombres")
            self._cp.add_section("nombres")
            for alias, destino in nombres.items():
                self._cp.set("nombres", alias, destino)

    def guardar(self):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo.with_suffix(".tmp")
        with self._candado:
            with open(temporal, "w", encoding="utf-8") as f:
                f.write("# Configuración de Kuruf. Se puede editar con el Bloc de notas.\n")
                self._cp.write(f)
        os.replace(temporal, self.archivo)
