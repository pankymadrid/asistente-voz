# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Conexión con calendarios populares (preparada en la 0.2.3, sin conectar todavía).

La conexión real se programa cuando el proyecto registre sus aplicaciones:
  - Google Calendar: autorización OAuth en el navegador (hay que registrar la
    aplicación en Google Cloud y pasar la revisión de permisos de Google).
  - Microsoft Outlook, Microsoft 365 y Outlook.com: OAuth con Microsoft Graph
    (hay que registrar la aplicación en Microsoft Entra).
  - Apple iCloud Calendar: CalDAV, con una "contraseña específica de app" que
    se crea en la cuenta de Apple (no la contraseña normal).
  - Cualquier calendario CalDAV (por ejemplo Nextcloud): dirección, usuario y
    contraseña.
  - Una dirección .ics (solo lectura): por ejemplo la dirección secreta en
    formato iCal que da Google Calendar.

Mientras tanto, la agenda propia (agenda.py) funciona sin internet y puede
importar y exportar archivos .ics, que todos estos calendarios entienden.
Las contraseñas y permisos se guardarán cifrados con credenciales.py.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TipoCalendario:
    clave: str
    nombre: str
    como: str               # cómo se conecta
    pide_cuenta: bool = True
    pide_direccion: bool = False


CALENDARIOS = [
    TipoCalendario("ninguno", "Solo la agenda del asistente (sin conectar)", "", pide_cuenta=False),
    TipoCalendario("google", "Google Calendar",
                   "Se autoriza en el navegador con tu cuenta de Google (OAuth)."),
    TipoCalendario("outlook", "Microsoft Outlook, Microsoft 365 u Outlook.com",
                   "Se autoriza en el navegador con tu cuenta de Microsoft (OAuth)."),
    TipoCalendario("icloud", "Apple iCloud Calendar",
                   "Con CalDAV y una contraseña específica de app creada en tu cuenta de Apple."),
    TipoCalendario("caldav", "Otro calendario CalDAV (por ejemplo Nextcloud)",
                   "Con la dirección CalDAV, tu usuario y tu contraseña.", pide_direccion=True),
    TipoCalendario("ics", "Una dirección .ics (solo lectura)",
                   "Con la dirección del calendario en formato iCal.", pide_cuenta=False, pide_direccion=True),
]
POR_CLAVE = {c.clave: c for c in CALENDARIOS}
OPCIONES = {c.clave: c.nombre for c in CALENDARIOS}

TEXTO_PENDIENTE = ("La conexión con {nombre} quedó preparada, pero todavía no funciona: se activará "
                   "cuando el proyecto registre sus aplicaciones. Mientras tanto, la agenda del asistente "
                   "funciona sin internet y puedes importar o exportar archivos .ics.")


def conectar(clave):
    """Intenta conectar. En la 0.2.3 siempre devuelve (False, explicación)."""
    tipo = POR_CLAVE.get(clave)
    if tipo is None or clave == "ninguno":
        return False, "No hay ningún calendario elegido."
    return False, TEXTO_PENDIENTE.format(nombre=tipo.nombre)
