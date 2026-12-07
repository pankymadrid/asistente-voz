# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Conexión a internet: saber si hay conexión y revisar Wi-Fi, cable y modo avión.

No envía nada a internet: le pregunta a Windows lo que ya sabe (Network List
Manager y los adaptadores de red). En Linux usa NetworkManager (nmcli).
"""

import logging
import shutil
import subprocess
import sys

log = logging.getLogger(__name__)

NETWORK_LIST_MANAGER = "{DCB00C01-570F-4A9B-8D69-199FDBA5723B}"
MEDIO_WIFI = 9       # NdisPhysicalMedium: 802.11
MEDIO_CABLE = 14     # NdisPhysicalMedium: 802.3 (Ethernet)
CONECTADO = 1        # MediaConnectState


def hay_internet():
    """True si el sistema dice que hay conexión a internet."""
    if sys.platform == "win32":
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            return bool(win32com.client.Dispatch(NETWORK_LIST_MANAGER).IsConnectedToInternet)
        except Exception:
            log.exception("No se pudo saber si hay internet")
            return True  # ante la duda, intentar
    if shutil.which("nmcli"):
        r = subprocess.run(["nmcli", "networking", "connectivity"], capture_output=True, text=True)
        return r.stdout.strip() == "full"
    return True


def _modo_avion():
    """True, False o None si no se puede saber."""
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\RadioManagement\SystemRadioState") as k:
            return winreg.QueryValueEx(k, "")[0] == 1
    except OSError:
        return None


def describir_conexion():
    """Frase corta con el estado del modo avión, el Wi-Fi y el cable."""
    if sys.platform != "win32":
        if shutil.which("nmcli"):
            r = subprocess.run(["nmcli", "-t", "-f", "TYPE,STATE", "device"], capture_output=True, text=True)
            partes = [linea.replace(":", ": ") for linea in r.stdout.splitlines()
                      if linea.split(":")[0] in ("wifi", "ethernet")]
            return "Estado de la red: " + ", ".join(partes) + "." if partes else "No encontré adaptadores de red."
        return "No puedo revisar la conexión en este sistema."

    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    partes = []
    avion = _modo_avion()
    if avion is not None:
        partes.append("El modo avión está activado" if avion else "El modo avión está apagado")
    wifi, cable = [], []
    try:
        wmi = win32com.client.GetObject(r"winmgmts:root\StandardCimv2")
        for a in wmi.ExecQuery("SELECT Name, MediaConnectState, NdisPhysicalMedium, HardwareInterface "
                               "FROM MSFT_NetAdapter WHERE HardwareInterface = TRUE"):
            conectado = a.MediaConnectState == CONECTADO
            if a.NdisPhysicalMedium == MEDIO_WIFI:
                wifi.append(conectado)
            elif a.NdisPhysicalMedium == MEDIO_CABLE:
                cable.append(conectado)
    except Exception:
        log.exception("No se pudieron leer los adaptadores de red")
        partes.append("no pude leer los adaptadores de red")
    if wifi:
        partes.append("el Wi-Fi está conectado" if any(wifi) else "el Wi-Fi está desconectado")
    if cable:
        partes.append("el cable de red está conectado" if any(cable) else "no hay cable de red conectado")
    partes.append("Windows dice que hay internet" if hay_internet() else "Windows dice que no hay internet")
    frase = ", ".join(partes) + "."
    return frase[0].upper() + frase[1:]
