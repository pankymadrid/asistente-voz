# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Órdenes del sistema: redes, Bluetooth, sonido y micrófonos (nuevo en 0.2.6).

Windows:
  - Redes: netsh wlan (red actual, señal, redes cercanas, conectar a una red
    ya guardada). Para una red nueva se abre la configuración de Windows.
  - Bluetooth: Windows.Devices.Radios y Windows.Devices.Bluetooth (WinRT), por
    medio de Windows PowerShell, que viene con Windows.
  - Sonido y micrófonos: Core Audio (IMMDeviceEnumerator, IAudioEndpointVolume)
    con ctypes. Para cambiar el dispositivo predeterminado se usa IPolicyConfig,
    la interfaz que usa el propio panel de sonido de Windows (no está
    documentada, pero la usan muchos programas libres desde Windows 7).
Linux: NetworkManager (nmcli), bluetoothctl y PulseAudio/PipeWire (pactl; desde
0.2.10, si no está pactl, wpctl de PipeWire). Lo de Linux está sin probar.
"""

import ctypes
import difflib
import logging
import re
import shutil
import subprocess
import sys

from . import com
from .entender import normalizar

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"
SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW


class NoDisponible(Exception):
    """El sistema no permite hacerlo (falta el programa, no hay adaptador...)."""


def _correr(comando, tiempo=20, entrada=None):
    opciones = {"capture_output": True, "timeout": tiempo}
    if EN_WINDOWS:
        opciones["creationflags"] = SIN_VENTANA
    else:
        # 0.2.11: pactl, nmcli y bluetoothctl traducen lo que escriben ("Nombre:" en vez de
        # "Name:", "Silencio: sí"): con LC_ALL=C contestan siempre igual y Kuruf los entiende.
        import os

        opciones["env"] = {**os.environ, "LC_ALL": "C.UTF-8", "LANGUAGE": ""}
    try:
        r = subprocess.run(comando, input=entrada, **opciones)
    except (OSError, subprocess.SubprocessError) as e:
        raise NoDisponible(str(e)) from e
    codificacion = "oem" if EN_WINDOWS and comando[0].lower().startswith("netsh") else "utf-8"
    return r.returncode, r.stdout.decode(codificacion, errors="replace")


def _parecido(buscado, opciones, minimo=0.5):
    """La opción más parecida a lo buscado (o None)."""
    b = normalizar(buscado)
    mejor, puntaje = None, 0.0
    for opcion in opciones:
        o = normalizar(opcion)
        p = 1.0 if b and (b == o or b in o.split() or b in o) else difflib.SequenceMatcher(None, b, o).ratio()
        if p > puntaje:
            mejor, puntaje = opcion, p
    return mejor if puntaje >= minimo else None


# ================================================================== redes

def _campos_netsh(texto):
    """'    SSID  : MiCasa' -> [('ssid', 'MiCasa'), ...] (clave normalizada)."""
    campos = []
    for linea in texto.splitlines():
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            campos.append((normalizar(clave), valor.strip()))
    return campos


def leer_interfaz_wifi(texto):
    """De 'netsh wlan show interfaces': {'estado', 'ssid', 'senal'}."""
    datos = {}
    for clave, valor in _campos_netsh(texto):
        if clave in ("estado", "state") and "estado" not in datos:
            datos["estado"] = normalizar(valor)
        elif clave == "ssid":
            datos["ssid"] = valor
        elif clave in ("senal", "signal"):
            datos["senal"] = int(re.sub(r"\D", "", valor) or 0)
    return datos


def red_actual():
    """{'wifi': {...} o None, 'cable': True/False/None}."""
    if EN_WINDOWS:
        wifi = None
        try:
            _, salida = _correr(["netsh", "wlan", "show", "interfaces"])
            datos = leer_interfaz_wifi(salida)
            if datos.get("estado") in ("conectado", "connected") and datos.get("ssid"):
                wifi = datos
        except NoDisponible:
            pass
        return {"wifi": wifi, "cable": _cable_windows()}
    if not shutil.which("nmcli"):
        raise NoDisponible("nmcli")
    _, salida = _correr(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL", "device", "wifi"])
    wifi = None
    for linea in salida.splitlines():
        partes = linea.split(":")
        if len(partes) >= 3 and partes[0] == "yes":
            wifi = {"ssid": partes[1], "senal": int(partes[2] or 0)}
    _, salida = _correr(["nmcli", "-t", "-f", "TYPE,STATE", "device"])
    cable = any(linea.startswith("ethernet:connected") for linea in salida.splitlines())
    return {"wifi": wifi, "cable": cable}


def _cable_windows():
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        wmi = win32com.client.GetObject(r"winmgmts:root\StandardCimv2")
        for a in wmi.ExecQuery("SELECT MediaConnectState, NdisPhysicalMedium FROM MSFT_NetAdapter "
                               "WHERE HardwareInterface = TRUE"):
            if a.NdisPhysicalMedium == 14 and a.MediaConnectState == 1:
                return True
        return False
    except Exception:
        log.exception("No se pudo saber si hay cable de red")
        return None


def redes_cercanas():
    """Nombres de las redes Wi-Fi que se ven, sin repetir."""
    if EN_WINDOWS:
        _, salida = _correr(["netsh", "wlan", "show", "networks"])
        nombres = [v for c, v in _campos_netsh(salida) if re.fullmatch(r"ssid \d+", c) and v]
    elif shutil.which("nmcli"):
        _, salida = _correr(["nmcli", "-t", "-f", "SSID", "device", "wifi", "list"])
        nombres = [linea.strip() for linea in salida.splitlines() if linea.strip()]
    else:
        raise NoDisponible("nmcli")
    return list(dict.fromkeys(nombres))


def redes_guardadas():
    if EN_WINDOWS:
        _, salida = _correr(["netsh", "wlan", "show", "profiles"])
        return [v for c, v in _campos_netsh(salida)
                if v and ("perfil de todos los usuarios" in c or "all user profile" in c or c == "perfil")]
    if shutil.which("nmcli"):
        _, salida = _correr(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"])
        return [linea.rsplit(":", 1)[0] for linea in salida.splitlines() if linea.endswith("wireless")]
    raise NoDisponible("nmcli")


def conectar_red(nombre):
    if EN_WINDOWS:
        codigo, salida = _correr(["netsh", "wlan", "connect", f"name={nombre}"])
    else:
        codigo, salida = _correr(["nmcli", "connection", "up", "id", nombre], tiempo=40)
    if codigo != 0:
        raise NoDisponible(salida.strip())


def abrir_config_wifi():
    if EN_WINDOWS:
        import os

        os.startfile("ms-settings:network-wifi")
    else:
        subprocess.Popen(["nm-connection-editor"] if shutil.which("nm-connection-editor") else ["xdg-open", "."])


# ================================================================== Bluetooth

_PS_WINRT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$m = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, $tipo) { $t = $m.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
"""
_PS_RADIO = _PS_WINRT + r"""
$radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
$bt = $radios | Where-Object { $_.Kind -eq 'Bluetooth' } | Select-Object -First 1
if (-not $bt) { 'SIN_BLUETOOTH'; exit }
if ('ACCION' -eq 'estado') { [string]$bt.State } else {
  Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
  [string](Await ($bt.SetStateAsync('ACCION')) ([Windows.Devices.Radios.RadioAccessStatus]))
}
"""
_PS_CONECTADOS = _PS_WINRT + r"""
[Windows.Devices.Bluetooth.BluetoothDevice,Windows.Devices.Bluetooth,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Bluetooth.BluetoothLEDevice,Windows.Devices.Bluetooth,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Enumeration.DeviceInformation,Windows.Devices.Enumeration,ContentType=WindowsRuntime] | Out-Null
$c = [Windows.Devices.Bluetooth.BluetoothConnectionStatus]::Connected
foreach ($sel in @([Windows.Devices.Bluetooth.BluetoothDevice]::GetDeviceSelectorFromConnectionStatus($c),
                   [Windows.Devices.Bluetooth.BluetoothLEDevice]::GetDeviceSelectorFromConnectionStatus($c))) {
  (Await ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync($sel)) ([Windows.Devices.Enumeration.DeviceInformationCollection])) | ForEach-Object { $_.Name }
}
"""


def _powershell(script):
    import base64

    codificado = base64.b64encode(("[Console]::OutputEncoding=[Text.Encoding]::UTF8\n" + script)
                                  .encode("utf-16-le")).decode("ascii")
    codigo, salida = _correr(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                              "-EncodedCommand", codificado], tiempo=30)
    if codigo != 0:
        raise NoDisponible(salida.strip())
    return salida.strip()


def bluetooth_encendido():
    """True, False, o lanza NoDisponible si no hay Bluetooth."""
    if EN_WINDOWS:
        r = _powershell(_PS_RADIO.replace("ACCION", "estado"))
        if "SIN_BLUETOOTH" in r:
            raise NoDisponible("sin Bluetooth")
        return r.strip().lower() == "on"
    if not shutil.which("bluetoothctl"):
        raise NoDisponible("bluetoothctl")
    _, salida = _correr(["bluetoothctl", "show"])
    if "Powered:" not in salida:
        raise NoDisponible("sin Bluetooth")
    return "Powered: yes" in salida


def cambiar_bluetooth(encender):
    if EN_WINDOWS:
        r = _powershell(_PS_RADIO.replace("ACCION", "On" if encender else "Off"))
        if "SIN_BLUETOOTH" in r:
            raise NoDisponible("sin Bluetooth")
        if r.strip().lower() not in ("allowed", ""):
            raise NoDisponible(r)
        return
    if not shutil.which("bluetoothctl"):
        raise NoDisponible("bluetoothctl")
    codigo, salida = _correr(["bluetoothctl", "power", "on" if encender else "off"])
    if codigo != 0:
        raise NoDisponible(salida)


def bluetooth_conectados():
    if EN_WINDOWS:
        return list(dict.fromkeys(n for n in _powershell(_PS_CONECTADOS).splitlines() if n.strip()))
    if not shutil.which("bluetoothctl"):
        raise NoDisponible("bluetoothctl")
    _, salida = _correr(["bluetoothctl", "devices", "Connected"])
    return [linea.split(" ", 2)[2] for linea in salida.splitlines() if linea.startswith("Device ")
            and len(linea.split(" ", 2)) == 3]


# ================================================================== sonido (Core Audio)

CLSID_ENUMERADOR = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
IID_ENUMERADOR = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
IID_VOLUMEN = "{5CDF2C82-841E-4546-9722-0CF74078229A}"
CLSID_POLICY_CONFIG = "{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}"
IID_POLICY_CONFIG = "{F8679F50-850A-41CF-9C72-430F290290C8}"
SALIDA, ENTRADA = 0, 1   # eRender, eCapture
ACTIVO = 1               # DEVICE_STATE_ACTIVE
# Cómo se llaman las salidas de un televisor: HDMI, audio de la tarjeta de video o la marca.
MARCAS_TV = ("tv", "televisor", "television", "hdmi", "display audio", "monitor", "amd high definition",
             "nvidia high definition", "intel(r) display", "hisense", "samsung", "lg ", "sony", "philips",
             "tcl", "xiaomi")


class PROPERTYKEY(ctypes.Structure):
    _fields_ = [("fmtid", com.GUID), ("pid", ctypes.c_ulong)]


def _clave_nombre():
    return PROPERTYKEY(com.guid("{A45C254E-DF1C-4EFD-8020-67D146A850E0}"), 14)  # PKEY_Device_FriendlyName


def _id_y_nombre(dispositivo):
    from . import com

    texto = ctypes.c_wchar_p()
    dispositivo.metodo(5, ctypes.POINTER(ctypes.c_wchar_p))(ctypes.byref(texto))  # GetId
    ident = texto.value
    ctypes.windll.ole32.CoTaskMemFree(texto)
    with dispositivo.obtener(4, (ctypes.c_ulong, 0)) as propiedades:  # OpenPropertyStore(STGM_READ)
        valor = com.VARIANT()
        propiedades.metodo(5, ctypes.POINTER(PROPERTYKEY), ctypes.POINTER(com.VARIANT))(
            ctypes.byref(_clave_nombre()), ctypes.byref(valor))
        nombre = valor.valor() or ""
        com.limpiar_propvariant(valor)
    return ident, nombre


def _enumerador():
    from . import com

    com.inicializar()
    return com.crear(CLSID_ENUMERADOR, IID_ENUMERADOR)


def dispositivos(flujo):
    """[(id, nombre)] de las salidas (SALIDA) o micrófonos (ENTRADA) activos."""
    if not EN_WINDOWS:
        return _dispositivos_linux(flujo)
    lista = []
    with _enumerador() as e:
        with e.obtener(3, (ctypes.c_int, flujo), (ctypes.c_ulong, ACTIVO)) as coleccion:  # EnumAudioEndpoints
            cuantos = ctypes.c_uint()
            coleccion.metodo(3, ctypes.POINTER(ctypes.c_uint))(ctypes.byref(cuantos))
            for i in range(cuantos.value):
                with coleccion.obtener(4, (ctypes.c_uint, i)) as d:
                    lista.append(_id_y_nombre(d))
    return lista


def predeterminado(flujo):
    """(id, nombre) del dispositivo predeterminado, o None."""
    if not EN_WINDOWS:
        return _predeterminado_linux(flujo)
    with _enumerador() as e:
        try:
            with e.obtener(4, (ctypes.c_int, flujo), (ctypes.c_int, 0)) as d:  # GetDefaultAudioEndpoint
                return _id_y_nombre(d)
        except OSError:
            return None


def cambiar_predeterminado(ident):
    """Deja el dispositivo como predeterminado para todo (consola, multimedia y comunicaciones)."""
    if not EN_WINDOWS:
        return _cambiar_predeterminado_linux(ident)
    from . import com

    com.inicializar()
    with com.crear(CLSID_POLICY_CONFIG, IID_POLICY_CONFIG) as politica:
        fijar = politica.metodo(13, ctypes.c_wchar_p, ctypes.c_int)  # SetDefaultEndpoint
        for rol in (0, 1, 2):
            fijar(ident, rol)


def _volumen_de(flujo):
    from . import com

    e = _enumerador()
    d = e.obtener(4, (ctypes.c_int, flujo), (ctypes.c_int, 0))
    e.soltar()
    v = ctypes.c_void_p()
    d.metodo(3, ctypes.POINTER(com.GUID), ctypes.c_ulong, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
        ctypes.byref(com.guid(IID_VOLUMEN)), com.CLSCTX_ALL, None, ctypes.byref(v))  # Activate
    d.soltar()
    return com.Interfaz(v)


def volumen(flujo=SALIDA):
    """(porcentaje, silenciado) del dispositivo predeterminado."""
    if not EN_WINDOWS:
        return _volumen_linux(flujo)
    with _volumen_de(flujo) as v:
        nivel = ctypes.c_float()
        v.metodo(9, ctypes.POINTER(ctypes.c_float))(ctypes.byref(nivel))  # GetMasterVolumeLevelScalar
        mudo = ctypes.c_int()
        v.metodo(15, ctypes.POINTER(ctypes.c_int))(ctypes.byref(mudo))  # GetMute
        return round(nivel.value * 100), bool(mudo.value)


def silenciar(flujo, silencio):
    if not EN_WINDOWS:
        return _silenciar_linux(flujo, silencio)
    with _volumen_de(flujo) as v:
        v.metodo(14, ctypes.c_int, ctypes.c_void_p)(1 if silencio else 0, None)  # SetMute


def elegir(buscado, lista):
    """(id, nombre) del dispositivo que calza con lo dicho: 'audífonos', 'parlantes', 'TV' o parte del nombre."""
    sinonimos = {
        "audifonos": ("auricular", "audifono", "headphone", "headset", "cascos"),
        "auriculares": ("auricular", "audifono", "headphone", "headset", "cascos"),
        "parlantes": ("altavoz", "altavoces", "parlante", "speaker", "bocina"),
        "altavoces": ("altavoz", "altavoces", "parlante", "speaker", "bocina"),
        "tv": MARCAS_TV,
        "tele": MARCAS_TV,
        "televisor": MARCAS_TV, "tele visor": MARCAS_TV,
        "headphones": ("auricular", "headphone", "headset"),
        "speakers": ("altavoz", "speaker", "parlante"),
    }
    b = normalizar(buscado)
    for palabra in b.split():
        for marca in sinonimos.get(palabra, ()):
            for ident, nombre in lista:
                if marca in normalizar(nombre):
                    return ident, nombre
    nombre = _parecido(buscado, [n for _, n in lista])
    return next(((i, n) for i, n in lista if n == nombre), None)


# ------------------------------------------------------------------ sonido en Linux (pactl)

def _pactl_lista(tipo):
    if not shutil.which("pactl"):
        raise NoDisponible("pactl")
    _, salida = _correr(["pactl", "list", tipo])
    lista, nombre = [], None
    for linea in salida.splitlines():
        linea = linea.strip()
        if linea.startswith("Name:"):
            nombre = linea.split(":", 1)[1].strip()
        elif linea.startswith("Description:") and nombre:
            if not nombre.endswith(".monitor"):
                lista.append((nombre, linea.split(":", 1)[1].strip()))
            nombre = None
    return lista


def leer_wpctl_status(texto):
    """0.2.10: de 'wpctl status' (PipeWire sin pactl): {'salida': [(id, nombre, predeterminado)],
    'entrada': [...]}, solo de la parte Audio."""
    resultado = {"salida": [], "entrada": []}
    en_audio, lista = False, None
    for linea in texto.splitlines():
        if linea and not linea[0].isspace() and linea[0] not in "│├└":
            en_audio = linea.strip() == "Audio"
            lista = None
            continue
        if not en_audio:
            continue
        limpia = linea.strip(" │├└─\t")
        if limpia.endswith(":"):
            lista = {"Sinks:": "salida", "Sources:": "entrada"}.get(limpia)
            continue
        if lista is None:
            continue
        m = re.match(r"^(\*)?\s*(\d+)\.\s+(.+?)(?:\s+\[[^\]]*\])?\s*$", limpia)
        if m:
            resultado[lista].append((m.group(2), m.group(3).strip(), bool(m.group(1))))
    return resultado


def _wpctl(flujo):
    _, salida = _correr(["wpctl", "status"])
    return leer_wpctl_status(salida)["salida" if flujo == SALIDA else "entrada"]


def _con_pactl():
    if shutil.which("pactl"):
        return True
    if shutil.which("wpctl"):
        return False
    raise NoDisponible("pactl ni wpctl")


def _dispositivos_linux(flujo):
    if not _con_pactl():
        return [(i, n) for i, n, _ in _wpctl(flujo)]
    return _pactl_lista("sinks" if flujo == SALIDA else "sources")


def _predeterminado_linux(flujo):
    if not _con_pactl():
        return next(((i, n) for i, n, defecto in _wpctl(flujo) if defecto), None)
    _, ident = _correr(["pactl", "get-default-sink" if flujo == SALIDA else "get-default-source"])
    ident = ident.strip()
    return next(((i, n) for i, n in _dispositivos_linux(flujo) if i == ident), (ident, ident))


def _cambiar_predeterminado_linux(ident):
    if not _con_pactl():
        _correr(["wpctl", "set-default", str(ident)])  # en PipeWire sirve para salidas y micrófonos
        return
    es_salida = any(i == ident for i, _ in _dispositivos_linux(SALIDA))
    _correr(["pactl", "set-default-sink" if es_salida else "set-default-source", ident])


def _volumen_linux(flujo):
    objetivo = "@DEFAULT_SINK@" if flujo == SALIDA else "@DEFAULT_SOURCE@"
    tipo = "sink" if flujo == SALIDA else "source"
    _, salida = _correr(["pactl", f"get-{tipo}-volume", objetivo])
    m = re.search(r"(\d+)%", salida)
    _, mudo = _correr(["pactl", f"get-{tipo}-mute", objetivo])
    return (int(m.group(1)) if m else 0), "yes" in mudo.lower() or "sí" in mudo.lower()


def _silenciar_linux(flujo, silencio):
    objetivo = "@DEFAULT_SINK@" if flujo == SALIDA else "@DEFAULT_SOURCE@"
    tipo = "sink" if flujo == SALIDA else "source"
    _correr(["pactl", f"set-{tipo}-mute", objetivo, "1" if silencio else "0"])
