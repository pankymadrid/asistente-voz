# -*- mode: python -*-
# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
#
# Receta de PyInstaller: arma el programa con Python incluido, en una carpeta.
# No usar directo: lo llama empaquetar\construir_windows.py.
#
# Crea dos ejecutables que comparten todo lo demás:
#   Kuruf.exe        Kuruf (nombre provisorio desde 0.2.5), sin consola
#   Kuruf-texto.exe  el modo texto, con consola (para probar)
# Los datos (modelo, sonidos, ordenes.ini, licencias...) los copia
# construir_windows.py al lado de los .exe.

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

PROYECTO = Path(SPECPATH).parent
ICONO = str(PROYECTO / "iconos" / "kuruf.ico")  # 0.2.5: la letra K
VERSION = str(PROYECTO / "construccion" / "version_windows.txt")

a = Analysis(
    [str(PROYECTO / "iniciar.pyw"), str(PROYECTO / "empaquetar" / "modo_texto.py")],
    pathex=[str(PROYECTO)],
    binaries=collect_dynamic_libs("vosk"),
    # dateparser (0.2.3) carga sus idiomas y zonas horarias al usarse: hay que incluirlos.
    datas=collect_data_files("dateparser") + collect_data_files("tzdata"),
    hiddenimports=["win32timezone", "win32cred", *collect_submodules("dateparser"), "tzlocal", "regex"],
    # 0.2.5: win32ui (Pythonwin, ventanas MFC) no se usa y es lo único que pedía mfc140u.dll,
    # que no viene en un Windows limpio. Sin él no hace falta instalar el Visual C++ Redistributable:
    # vcruntime140.dll, vcruntime140_1.dll y msvcp140.dll ya van dentro del programa.
    excludes=["tkinter", "matplotlib", "PyInstaller", "Xlib", "PIL", "win32ui", "pythonwin", "win32uiole", "dde",
              # 0.2.6: piezas de Python y de wx que Kuruf no usa (más liviano para equipos con pocos recursos).
              "setuptools", "pkg_resources", "pip", "lib2to3", "idlelib", "test", "pydoc_data", "xmlrpc",
              "wx.lib", "wx.py", "wx.tools", "pyatspi"],
    noarchive=False,
)


def _sirve(entrada):
    """Saca los archivos ASIO de PortAudio (licencia propia de Steinberg, no se
    necesitan) y las variantes de 32 bits y ARM, que este programa no usa."""
    nombre = Path(entrada[0]).name.lower()
    return not ("-asio" in nombre or "32bit" in nombre or "arm64" in nombre)


a.binaries = [b for b in a.binaries if _sirve(b)]
# La clave privada de los códigos de agradecimiento nunca va en el programa.
a.datas = [d for d in a.datas if "claves-privadas" not in d[1].replace("\\", "/")]

pyz = PYZ(a.pure)

asistente = EXE(
    pyz, [s for s in a.scripts if s[0] != "modo_texto"],
    exclude_binaries=True, name="Kuruf", console=False, upx=False,  # 0.2.6: sin UPX (los antivirus lo marcan)
    icon=ICONO, version=VERSION, contents_directory=".",
)
texto = EXE(
    pyz, [s for s in a.scripts if s[0] != "iniciar"],
    exclude_binaries=True, name="Kuruf-texto", console=True, upx=False,
    icon=ICONO, version=VERSION, contents_directory=".",
)
coll = COLLECT(asistente, texto, a.binaries, a.datas, name="Kuruf", upx=False)
