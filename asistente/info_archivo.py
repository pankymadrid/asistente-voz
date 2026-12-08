# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Información del archivo marcado (nuevo en 0.2.6).

Sirve con el archivo o carpeta seleccionado en el Explorador de archivos o en el
escritorio, y con un resultado de búsqueda de Kuruf ("el número dos").
"dime la ruta", "carpeta contenedora", "abre la carpeta", "qué tamaño tiene",
"qué formato es", "cuándo se modificó", "copia la ruta" y "dónde está instalado
Brave".

- Windows: la selección se lee con Shell.Application (la ventana del
  Explorador que está al frente) o, en el escritorio, con FindWindowSW.
- Linux: los administradores de archivos (Nemo, Thunar) no dan la selección a
  otros programas de forma estándar; se usa un resultado de búsqueda.
"""

import datetime
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"
SWC_DESKTOP, SWFO_NEEDDISPATCH = 8, 1
LIMITE_CARPETA = 3.0  # segundos para sumar el tamaño de una carpeta

# Extensión -> (tipo en español, tipo en inglés).
FORMATOS = {}
for _exts, _es, _en in [
    ((".doc", ".docx", ".docm", ".dot", ".dotx"), "un documento de Word", "a Word document"),
    ((".odt",), "un documento de LibreOffice Writer", "a LibreOffice Writer document"),
    ((".rtf",), "un documento de texto enriquecido", "a rich text document"),
    ((".txt", ".md", ".log", ".ini", ".csv"), "un archivo de texto", "a text file"),
    ((".pdf",), "un documento PDF", "a PDF document"),
    ((".xls", ".xlsx", ".xlsm", ".ods"), "una hoja de cálculo", "a spreadsheet"),
    ((".ppt", ".pptx", ".odp"), "una presentación", "a presentation"),
    ((".jpg", ".jpeg", ".png", ".gif", ".bmp", ".heic", ".webp", ".tif", ".tiff", ".svg", ".ico"),
     "una imagen", "an image"),
    ((".mp3", ".wav", ".ogg", ".flac", ".m4a", ".wma", ".opus", ".aac"), "música o audio", "music or audio"),
    ((".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"), "un video", "a video"),
    ((".exe", ".msi", ".bat", ".cmd", ".com", ".appimage"), "un programa", "a program"),
    ((".lnk", ".url", ".desktop"), "un acceso directo", "a shortcut"),
    ((".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"), "un archivo comprimido", "a compressed file"),
    ((".html", ".htm"), "una página web", "a web page"),
    ((".py", ".js", ".ps1", ".sh", ".c", ".cpp", ".java"), "código de programa", "program code"),
    ((".epub", ".mobi"), "un libro electrónico", "an e-book"),
    ((".deb", ".rpm"), "un paquete de instalación de Linux", "a Linux installation package"),
    ((".iso",), "una imagen de disco", "a disk image"),
]:
    for _ext in _exts:
        FORMATOS[_ext] = (_es, _en)


# ------------------------------------------------------------------ selección del Explorador

def seleccion_explorador():
    """Rutas seleccionadas en la ventana del Explorador que está al frente (o en el escritorio).

    [] si no hay nada seleccionado; None si al frente no hay un Explorador ni el escritorio."""
    if not EN_WINDOWS:
        return None
    import ctypes

    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    frente = ctypes.windll.user32.GetForegroundWindow()
    clase = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetClassNameW(frente, clase, 256)
    try:
        shell = win32com.client.Dispatch("Shell.Application")
        for ventana in shell.Windows():
            try:
                if int(ventana.HWND) == frente:
                    return [item.Path for item in ventana.Document.SelectedItems()]
            except Exception:
                continue
        if clase.value in ("Progman", "WorkerW"):
            ventanas = win32com.client.Dispatch("{9BA05972-F6A8-11CF-A442-00A0C90A8F39}")
            escritorio = ventanas.FindWindowSW(0, 0, SWC_DESKTOP, 0, SWFO_NEEDDISPATCH)
            return [item.Path for item in escritorio.Document.SelectedItems()]
    except Exception:
        log.exception("No se pudo leer la selección del Explorador")
    return None


# ------------------------------------------------------------------ datos del archivo

def formato(ruta, idioma="es"):
    p = Path(ruta)
    if p.is_dir():
        return "una carpeta" if idioma != "en" else "a folder"
    ext = p.suffix.lower()
    conocido = FORMATOS.get(ext)
    if conocido:
        tipo = conocido[1 if idioma == "en" else 0]
    else:
        tipo = _tipo_windows(ruta)
        tipo = (f"un archivo de tipo {tipo}" if idioma != "en" else f"a file of type {tipo}") if tipo else             ("un archivo" if idioma != "en" else "a file")
    if not ext:
        return tipo
    extension = ext[1:].upper()
    if idioma == "en":
        return f"{tipo}, extension {extension}"
    return f"{tipo}, extensión {extension}"


def _tipo_windows(ruta):
    """Nombre del tipo de archivo según Windows (SHGetFileInfo), o ""."""
    if not EN_WINDOWS:
        return ""
    import ctypes
    from ctypes import wintypes

    class SHFILEINFOW(ctypes.Structure):
        _fields_ = [("hIcon", wintypes.HANDLE), ("iIcon", ctypes.c_int), ("dwAttributes", wintypes.DWORD),
                    ("szDisplayName", ctypes.c_wchar * 260), ("szTypeName", ctypes.c_wchar * 80)]

    info = SHFILEINFOW()
    SHGFI_TYPENAME, SHGFI_USEFILEATTRIBUTES = 0x400, 0x10
    if ctypes.windll.shell32.SHGetFileInfoW(str(ruta), 0x80, ctypes.byref(info), ctypes.sizeof(info),
                                            SHGFI_TYPENAME | SHGFI_USEFILEATTRIBUTES):
        return info.szTypeName
    return ""


def tamano_bytes(ruta, limite=LIMITE_CARPETA):
    """(bytes, completo). En una carpeta suma los archivos hasta el límite de tiempo."""
    p = Path(ruta)
    if p.is_file():
        return p.stat().st_size, True
    total, fin = 0, time.time() + limite
    for raiz, _, archivos in os.walk(p):
        for a in archivos:
            try:
                total += (Path(raiz) / a).stat().st_size
            except OSError:
                pass
        if time.time() > fin:
            return total, False
    return total, True


def decir_tamano(n, idioma="es"):
    """1536 -> '1,5 kilobytes' (redondeado)."""
    unidades = (("bytes", "bytes"), ("kilobytes", "kilobytes"), ("megabytes", "megabytes"),
                ("gigabytes", "gigabytes"), ("terabytes", "terabytes"))
    valor, i = float(n), 0
    while valor >= 1024 and i < len(unidades) - 1:
        valor /= 1024
        i += 1
    nombre = unidades[i][1 if idioma == "en" else 0]
    if i == 0:
        if n == 1:
            return "1 byte"
        return f"{n} {nombre}"
    texto = f"{valor:.0f}" if valor >= 10 else f"{valor:.1f}".rstrip("0").rstrip(".")
    if idioma != "en":
        texto = texto.replace(".", ",")
    return f"{texto} {nombre}"


def fecha_modificacion(ruta):
    return datetime.datetime.fromtimestamp(Path(ruta).stat().st_mtime)


# ------------------------------------------------------------------ acciones

def copiar_al_portapapeles(texto):
    if EN_WINDOWS:
        import win32clipboard

        for _ in range(10):  # otro programa puede tener el portapapeles abierto un momento
            try:
                win32clipboard.OpenClipboard()
                break
            except Exception:
                time.sleep(0.05)
        else:
            raise OSError("portapapeles ocupado")
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(texto, win32clipboard.CF_UNICODETEXT)
        finally:
            win32clipboard.CloseClipboard()
        return
    for comando in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
        if shutil.which(comando[0]):
            subprocess.run(comando, input=texto.encode("utf-8"), timeout=5)
            return
    raise OSError("no hay xclip, xsel ni wl-copy")


def mostrar_en_carpeta(ruta):
    """Abre la carpeta contenedora con el archivo marcado."""
    if EN_WINDOWS:
        subprocess.Popen(["explorer.exe", "/select,", str(ruta)])
    else:
        subprocess.Popen(["xdg-open", str(Path(ruta).parent)])


def destino_de_acceso(ruta):
    """Ruta del programa al que apunta un acceso directo .lnk (o la misma ruta)."""
    if not str(ruta).lower().endswith(".lnk") or not EN_WINDOWS:
        return str(ruta)
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        destino = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(ruta)).TargetPath
        return destino or str(ruta)
    except Exception:
        log.exception("No se pudo leer el acceso directo %s", ruta)
        return str(ruta)


def ruta_programa(destino):
    """Ruta completa de un programa: acceso directo, ruta o nombre como notepad.exe."""
    destino = destino_de_acceso(destino)
    if os.path.isabs(destino):
        return destino
    return shutil.which(destino) or destino
