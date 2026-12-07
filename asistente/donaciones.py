# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Donaciones y códigos de agradecimiento (ver instalador-y-primer-inicio.md).

- El programa es gratuito y libre. Donar nunca bloquea ninguna función.
- Una vez al mes, al iniciar, se pide amablemente una donación.
- No se vuelve a pedir si la persona marcó "Ya doné", donó desde la ventana,
  o ingresó un código de agradecimiento válido.
- A quienes ya donaron: una vez al año, contado desde la instalación, un
  mensaje de agradecimiento que invita a volver a donar.

Códigos de agradecimiento: van firmados con Ed25519 por el proyecto. El
programa solo lleva la clave pública y los revisa sin internet. La clave
privada la guarda solo Punky (ver herramientas/codigos_agradecimiento.py).
"""

import base64
import datetime
import logging
import os

from . import ed25519
from .configuracion import carpeta_datos, enlace

log = logging.getLogger(__name__)

# Clave pública del proyecto. La privada NO está en el repositorio.
CLAVE_PUBLICA = bytes.fromhex("008e4a63a7bd4f3adcce7edf55bac5420e404f62e7530a6bd60edfd829f7e538")

PREFIJO = "ASV"
VERSION_CODIGO = 1
FECHA_BASE = datetime.date(2026, 1, 1)
TIPOS = {"D": "donación", "P": "pago", "E": "institución o empresa"}
DIAS_ENTRE_PEDIDOS = 30
ARCHIVO_CODIGO_INSTALADOR = "codigo-instalador.txt"

TEXTO_PEDIR = (
    "Kuruf es gratuito y libre, y lo seguirá siendo. "
    "Si te sirve y puedes, ayúdanos con un donativo para seguir mejorándolo. "
    "Donar es voluntario: nunca se bloquea ninguna función.")
TEXTO_AGRADECER = (
    "Gracias por apoyar este proyecto. Sin donativos como el tuyo, no podría existir. "
    "Si puedes, ayúdanos a seguir un año más.")
TEXTO_SIN_PAGINA = (
    "La página de donaciones todavía no está lista. Gracias por querer ayudar; "
    "puedes volver a intentarlo más adelante desde la configuración.")
TEXTO_PLAN_EMPRESARIAL = (
    "Para instituciones y empresas hay un plan empresarial de pago: instalación en varios "
    "equipos, capacitación, soporte prioritario, ajustes a medida y factura. El programa "
    "sigue siendo libre y gratuito también para ellas (licencia GPL); lo que se paga es el servicio.")

# Para que se pueda escribir el código sin confundir letras parecidas a números.
_PARECIDOS = str.maketrans({"0": "O", "1": "I", "8": "B", "9": "G"})


# ------------------------------------------------------------------ códigos

def crear_codigo(privada, tipo="D", fecha=None, ident=None):
    """Crea un código firmado. Solo lo usa la herramienta de Punky."""
    if tipo not in TIPOS:
        raise ValueError(f"Tipo desconocido: {tipo}")
    fecha = fecha or datetime.date.today()
    dias = (fecha - FECHA_BASE).days
    if not 0 <= dias < 65536:
        raise ValueError("Fecha fuera de rango")
    ident = os.urandom(4) if ident is None else ident
    datos = bytes([VERSION_CODIGO]) + tipo.encode("ascii") + dias.to_bytes(2, "big") + ident
    firma = ed25519.firmar(privada, datos)
    texto = base64.b32encode(datos + firma).decode("ascii").rstrip("=")
    grupos = [texto[i:i + 6] for i in range(0, len(texto), 6)]
    return PREFIJO + "-" + "-".join(grupos)


def leer_codigo(texto, publica=None):
    """Revisa un código. Devuelve {tipo, fecha, id} si es válido, o None."""
    publica = publica or CLAVE_PUBLICA
    if not texto:
        return None
    limpio = "".join(c for c in texto.upper() if c.isalnum())
    if limpio.startswith(PREFIJO):
        limpio = limpio[len(PREFIJO):]
    limpio = limpio.translate(_PARECIDOS)
    try:
        crudo = base64.b32decode(limpio + "=" * (-len(limpio) % 8))
    except (ValueError, TypeError):
        return None
    if len(crudo) != 8 + 64:
        return None
    datos, firma = crudo[:8], crudo[8:]
    if datos[0] != VERSION_CODIGO or not ed25519.verificar(publica, datos, firma):
        return None
    tipo = chr(datos[1])
    if tipo not in TIPOS:
        return None
    fecha = FECHA_BASE + datetime.timedelta(days=int.from_bytes(datos[2:4], "big"))
    return {"tipo": tipo, "fecha": fecha, "id": datos[4:].hex()}


# ------------------------------------------------------------- calendario

def _fecha(texto):
    try:
        return datetime.date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def anios_completos(desde, hoy):
    """Años cumplidos entre dos fechas (como una edad)."""
    return hoy.year - desde.year - ((hoy.month, hoy.day) < (desde.month, desde.day))


class Donaciones:
    def __init__(self, config, publica=None):
        self.config = config
        self.publica = publica

    def _guardar(self):
        try:
            self.config.guardar()
        except OSError:
            log.exception("No se pudo guardar el estado de las donaciones")

    @property
    def ya_dono(self):
        return self.config.get("donaciones", "ya_dono")

    def que_mostrar(self, hoy=None):
        """"pedir", "agradecer" o None. La primera vez solo anota la fecha."""
        hoy = hoy or datetime.date.today()
        instalado = _fecha(self.config.get("donaciones", "instalado"))
        if instalado is None or instalado > hoy:
            self.config.set("donaciones", "instalado", hoy.isoformat())
            self._guardar()
            return None
        if self.ya_dono:
            anios = anios_completos(instalado, hoy)
            if anios >= 1 and self.config.get("donaciones", "agradecimiento_anio") < anios:
                return "agradecer"
            return None
        base = _fecha(self.config.get("donaciones", "ultimo_pedido")) or instalado
        if (hoy - base).days >= DIAS_ENTRE_PEDIDOS:
            return "pedir"
        return None

    def mostrado(self, que, hoy=None):
        """Anota que se mostró la ventana, para no repetirla antes de tiempo."""
        hoy = hoy or datetime.date.today()
        if que == "agradecer":
            instalado = _fecha(self.config.get("donaciones", "instalado")) or hoy
            self.config.set("donaciones", "agradecimiento_anio", anios_completos(instalado, hoy))
        else:
            self.config.set("donaciones", "ultimo_pedido", hoy.isoformat())
        self._guardar()

    def ya_done(self):
        """"Ya doné": se cree por confianza, sin código."""
        self.config.set("donaciones", "ya_dono", True)
        self._guardar()

    def usar_codigo(self, texto):
        """Si el código es válido, apaga la ventana mensual. Devuelve la info o None."""
        info = leer_codigo(texto, self.publica)
        if info is None:
            return None
        self.config.set("donaciones", "codigo", texto.strip())
        self.config.set("donaciones", "ya_dono", True)
        self._guardar()
        return info

    def revisar_codigo_instalador(self, carpeta=None):
        """El instalador deja el código en un archivo; aquí se usa y se borra ese archivo."""
        archivo = (carpeta or carpeta_datos()) / ARCHIVO_CODIGO_INSTALADOR
        if not archivo.exists():
            return None
        try:
            texto = archivo.read_text(encoding="utf-8-sig").strip()
        except OSError:
            return None
        info = self.usar_codigo(texto) if texto else None
        try:
            archivo.unlink()
        except OSError:
            log.exception("No se pudo borrar %s", archivo)
        return info


def pagina_donaciones():
    return enlace("donaciones")


def pagina_plan_empresarial():
    return enlace("plan_empresarial")
