# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Guardar claves cifradas con el sistema, nunca en texto plano.

- Windows: Administrador de credenciales (credenciales genéricas, cifradas por
  Windows con la cuenta del usuario). Se usa pywin32 (win32cred).
- Linux: el llavero del escritorio (GNOME Keyring o KWallet) con secret-tool
  (paquete libsecret-tools). Sin probar todavía.

Cada clave se guarda con el nombre "AsistenteVoz/<tipo>/<nombre>", por ejemplo
"AsistenteVoz/ia/deepseek". Las claves nunca se escriben en el registro.
"""

import logging
import shutil
import subprocess
import sys

log = logging.getLogger(__name__)

PREFIJO = "AsistenteVoz"  # 0.2.5: se mantiene con el nombre Kuruf, para no perder las claves ya guardadas


class SinLlavero(Exception):
    """No hay dónde guardar claves cifradas (por ejemplo, Linux sin secret-tool)."""


def _nombre(tipo, nombre):
    return f"{PREFIJO}/{tipo}/{nombre}"


def guardar(tipo, nombre, secreto):
    if sys.platform == "win32":
        import win32cred

        win32cred.CredWrite({
            "Type": win32cred.CRED_TYPE_GENERIC,
            "TargetName": _nombre(tipo, nombre),
            "UserName": nombre,
            "CredentialBlob": secreto,
            "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
            "Comment": "Clave guardada por Kuruf (asistente de voz)",
        }, 0)
        return
    if not shutil.which("secret-tool"):
        raise SinLlavero("Falta secret-tool (paquete libsecret-tools).")
    r = subprocess.run(["secret-tool", "store", f"--label={_nombre(tipo, nombre)}",
                        "aplicacion", PREFIJO, "tipo", tipo, "nombre", nombre],
                       input=secreto.encode("utf-8"), capture_output=True, timeout=30)
    if r.returncode != 0:
        raise SinLlavero("El llavero no guardó la clave.")


def leer(tipo, nombre):
    """La clave guardada, o "" si no hay."""
    try:
        if sys.platform == "win32":
            import pywintypes
            import win32cred

            try:
                c = win32cred.CredRead(_nombre(tipo, nombre), win32cred.CRED_TYPE_GENERIC, 0)
            except pywintypes.error:
                return ""
            blob = c.get("CredentialBlob") or b""
            return blob.decode("utf-16-le") if isinstance(blob, bytes) else str(blob)
        if not shutil.which("secret-tool"):
            return ""
        r = subprocess.run(["secret-tool", "lookup", "aplicacion", PREFIJO, "tipo", tipo, "nombre", nombre],
                           capture_output=True, timeout=30)
        return r.stdout.decode("utf-8") if r.returncode == 0 else ""
    except Exception:
        log.exception("No se pudo leer una clave del llavero")
        return ""


def hay(tipo, nombre):
    return bool(leer(tipo, nombre))


def borrar(tipo, nombre):
    try:
        if sys.platform == "win32":
            import pywintypes
            import win32cred

            try:
                win32cred.CredDelete(_nombre(tipo, nombre), win32cred.CRED_TYPE_GENERIC, 0)
            except pywintypes.error:
                pass
            return
        if shutil.which("secret-tool"):
            subprocess.run(["secret-tool", "clear", "aplicacion", PREFIJO, "tipo", tipo, "nombre", nombre],
                           capture_output=True, timeout=30)
    except Exception:
        log.exception("No se pudo borrar una clave del llavero")
