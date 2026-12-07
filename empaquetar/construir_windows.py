# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arma el instalador .exe para Windows.

Uso, desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe empaquetar\\construir_windows.py

Pasos:
1. PyInstaller arma el programa con Python incluido en construccion\\dist\\AsistenteVoz
   (AsistenteVoz.exe y AsistenteVoz-texto.exe).
2. Copia al lado los datos: modelo de Vosk, sonidos (con el canto), ordenes.ini,
   proyecto.ini, chistes.ini, recetas.ini, manifiesto.txt, licencias, COPYING,
   CREDITOS.md, LICENCIAS.md, PRIVACIDAD.md y PERMISOS.txt.
3. Revisa que no vayan archivos prohibidos (ASIO, la clave privada).
4. Prepara los textos que muestra el instalador (en RTF, que se lee con NVDA).
5. Prepara NVDA en construccion\\nvda (lo descarga de nvaccess.org si falta): el
   instalador oficial, para ofrecerlo si no hay lector de pantalla, y
   nvdaControllerClient.dll, para que el instalador hable por NVDA.
6. Si encuentra Inno Setup (ISCC.exe), compila dist\\AsistenteVoz-VERSION-instalador.exe.
7. Con --portable (nuevo en 0.2.4), arma además la versión para pendrive:
   dist\\AsistenteVoz-VERSION-portable (carpeta) y dist\\AsistenteVoz-VERSION-portable.zip,
   con el programa, portable.ini, la carpeta NVDA (instalador y licencia) y LEEME.txt.
   Con --solo-portable, arma solo eso (sin compilar el instalador).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
EMPAQUETAR = PROYECTO / "empaquetar"
CONSTRUCCION = PROYECTO / "construccion"
PROGRAMA = CONSTRUCCION / "dist" / "AsistenteVoz"
TEXTOS = CONSTRUCCION / "textos"
SALIDA = PROYECTO / "dist"

sys.path.insert(0, str(PROYECTO))

DATOS = ["ordenes.ini", "proyecto.ini", "COPYING", "CREDITOS.md", "LICENCIAS.md",
         "PRIVACIDAD.md", "PERMISOS.txt",
         # Nuevos en 0.2.3: se pueden editar con el Bloc de notas.
         "chistes.ini", "recetas.ini", "manifiesto.txt",
         # Nuevos en 0.2.4: textos en español e inglés, y órdenes en inglés.
         "textos_es.ini", "textos_en.ini", "ordenes_en.ini"]
CARPETAS = ["sonidos", "licencias", "lib", "modelos"]
PROHIBIDOS = ("-asio", "clave-privada", "claves-privadas")


def version():
    texto = (PROYECTO / "asistente" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'VERSION = "([^"]+)"', texto).group(1)


def numeros(v):
    partes = [int(p) for p in re.findall(r"\d+", v)][:4]
    return tuple(partes + [0] * (4 - len(partes)))


def escribir_version_windows(v):
    n = numeros(v)
    CONSTRUCCION.mkdir(exist_ok=True)
    (CONSTRUCCION / "version_windows.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={n}, prodvers={n}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('0C0A04B0', [
      StringStruct('CompanyName', 'Proyecto Asistente de voz'),
      StringStruct('FileDescription', 'Asistente de voz accesible'),
      StringStruct('FileVersion', '{v}'),
      StringStruct('InternalName', 'AsistenteVoz'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026 Punky y colaboradores. GPL 2 o posterior.'),
      StringStruct('OriginalFilename', 'AsistenteVoz.exe'),
      StringStruct('ProductName', 'Asistente de voz'),
      StringStruct('ProductVersion', '{v}')])]),
    VarFileInfo([VarStruct('Translation', [3082, 1200])])
  ]
)
""", encoding="utf-8")


def crear_icono():
    """El mismo ícono del área de notificación: círculo azul con una A blanca."""
    destino = EMPAQUETAR / "asistente.ico"
    if destino.exists():
        return
    import wx

    app = wx.App(False)
    bmp = wx.Bitmap(48, 48, 32)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(255, 255, 255)))
    dc.Clear()
    azul = wx.Colour(20, 90, 200)
    dc.SetBrush(wx.Brush(azul))
    dc.SetPen(wx.Pen(azul))
    dc.DrawCircle(24, 24, 23)
    dc.SetTextForeground(wx.Colour(255, 255, 255))
    dc.SetFont(wx.Font(24, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
    ancho, alto = dc.GetTextExtent("A")
    dc.DrawText("A", (48 - ancho) // 2, (48 - alto) // 2)
    dc.SelectObject(wx.NullBitmap)
    imagen = bmp.ConvertToImage()
    imagen.SetMaskColour(255, 255, 255)
    imagen.SaveFile(str(destino), wx.BITMAP_TYPE_ICO)
    app.Destroy()


def pyinstaller():
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--distpath", str(CONSTRUCCION / "dist"),
                    "--workpath", str(CONSTRUCCION / "build"),
                    str(EMPAQUETAR / "asistente.spec")], check=True, cwd=PROYECTO)


def copiar_datos():
    for nombre in DATOS:
        shutil.copy2(PROYECTO / nombre, PROGRAMA / nombre)
    for carpeta in CARPETAS:
        destino = PROGRAMA / carpeta
        if destino.exists():
            shutil.rmtree(destino)
        shutil.copytree(PROYECTO / carpeta, destino,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def revisar_prohibidos(carpeta=PROGRAMA):
    malos = [str(p) for p in carpeta.rglob("*") if any(x in p.name.lower() for x in PROHIBIDOS)]
    if malos:
        raise SystemExit("Hay archivos que no deben ir en el instalador:\n" + "\n".join(malos))


def a_rtf(texto):
    """Texto -> RTF solo con caracteres ASCII (los acentos van como \\uN?)."""
    partes = [r"{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\f0\fs20 "]
    for c in texto:
        if c == "\n":
            partes.append("\\par\n")
        elif c in "\\{}":
            partes.append("\\" + c)
        elif c == "\t":
            partes.append("\\tab ")
        elif ord(c) < 128:
            partes.append(c)
        else:
            n = ord(c)
            if n > 0xFFFF:  # fuera del plano básico: dos unidades UTF-16
                n -= 0x10000
                for u in (0xD800 + (n >> 10), 0xDC00 + (n & 0x3FF)):
                    partes.append(f"\\u{u - 65536}?")
                continue
            partes.append(f"\\u{n if n < 32768 else n - 65536}?")
    partes.append("}")
    return "".join(partes)


def preparar_textos():
    TEXTOS.mkdir(parents=True, exist_ok=True)
    for nombre, origen in (("licencia", "COPYING"), ("permisos", "PERMISOS.txt"),
                           ("privacidad", "PRIVACIDAD.md")):
        texto = (PROYECTO / origen).read_text(encoding="utf-8")
        (TEXTOS / f"{nombre}.rtf").write_text(a_rtf(texto), encoding="ascii")
        # Copia para guardar en Documentos: UTF-8 con BOM, para que el Bloc de notas muestre los acentos.
        (TEXTOS / f"{nombre}.txt").write_text(texto, encoding="utf-8-sig")


NVDA = CONSTRUCCION / "nvda"
API_NVDA = "https://api.nvaccess.org/nvdaUpdateCheck?versionType=stable&version=2024.1"
DESCARGAS_NVDA = "https://download.nvaccess.org/releases"


def preparar_nvda():
    """Deja en construccion\\nvda el instalador oficial de NVDA y el controlador de 32 bits.

    Si faltan, los descarga de nvaccess.org y revisa el SHA-1 que publica NV Access.
    Devuelve el nombre del instalador de NVDA, o None si no se pudo (el instalador
    del asistente se arma igual, pero sin la opción de instalar NVDA).
    """
    import hashlib
    import io
    import urllib.request
    import zipfile

    NVDA.mkdir(parents=True, exist_ok=True)
    existentes = sorted(NVDA.glob("nvda_*.exe"))
    controlador = NVDA / "nvdaControllerClient.dll"
    if existentes and controlador.exists():
        return existentes[-1].name
    try:
        datos = urllib.request.urlopen(API_NVDA, timeout=30).read().decode()
        info = dict(linea.split(": ", 1) for linea in datos.splitlines() if ": " in linea)
        v = info["version"]
        exe = NVDA / f"nvda_{v}.exe"
        if not exe.exists():
            contenido = urllib.request.urlopen(info["launcherUrl"], timeout=600).read()
            if hashlib.sha1(contenido).hexdigest() != info["launcherHash"].lower():
                raise ValueError("el instalador de NVDA descargado no coincide con su SHA-1")
            exe.write_bytes(contenido)
        if not controlador.exists():
            z = urllib.request.urlopen(f"{DESCARGAS_NVDA}/{v}/nvda_{v}_controllerClient.zip",
                                       timeout=120).read()
            with zipfile.ZipFile(io.BytesIO(z)) as archivo:
                controlador.write_bytes(archivo.read("x86/nvdaControllerClient.dll"))
        return exe.name
    except Exception as e:  # sin internet, por ejemplo
        print(f"Atención: no pude preparar NVDA ({e}).")
        return None


def buscar_iscc(indicado=None):
    candidatos = [indicado] if indicado else []
    candidatos += [shutil.which("ISCC.exe") or shutil.which("iscc")]
    for base in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles(x86)", ""),
                 os.environ.get("ProgramFiles", "")):
        for sub in ("Programs\\Inno Setup 7", "Programs\\Inno Setup 6", "Inno Setup 7", "Inno Setup 6"):
            candidatos.append(str(Path(base) / sub / "ISCC.exe"))
    for c in candidatos:
        if c and Path(c).exists():
            return c
    return None


def compilar_instalador(iscc, v, nvda_exe=None):
    from asistente.configuracion import enlace

    SALIDA.mkdir(exist_ok=True)
    opciones = [f"/DAppVersion={v}", f"/DUrlDonaciones={enlace('donaciones')}",
                f"/DFuente={PROGRAMA}", f"/DTextos={TEXTOS}", f"/DSalida={SALIDA}",
                f"/DNvdaDir={NVDA}"]
    if nvda_exe:
        opciones.append(f"/DNvdaExe={nvda_exe}")
    subprocess.run([iscc, *opciones, str(EMPAQUETAR / "instalador.iss")], check=True, cwd=EMPAQUETAR)
    return SALIDA / f"AsistenteVoz-{v}-instalador.exe"


# ------------------------------------------------------------------ versión portable (0.2.4)

PORTABLE_INI = """# Asistente de voz - versión portable (pendrive).
# Mientras este archivo esté junto a AsistenteVoz.exe, el asistente guarda todo en la
# carpeta "datos" de aquí mismo y no escribe nada en el computador (ni en %APPDATA%
# ni en el registro de Windows). No lo borres.
[portable]
version = {v}
"""

LEEME_PORTABLE = """ASISTENTE DE VOZ {v} - VERSIÓN PORTABLE (PENDRIVE)

Español
1. Abre AsistenteVoz.exe con Enter.
2. Si aparece "Windows protegió su PC": aprieta Tab hasta "Más información" y Enter;
   después Tab hasta "Ejecutar de todas formas" y Enter.
3. La primera vez te pregunta el idioma: Español, aprieta 1. English, aprieta 2.
   Después se abre el tutorial con los comandos básicos.
4. Tus datos (configuración, agenda y registro) quedan en la carpeta "datos" del
   pendrive. En el computador no queda nada.
5. Si el computador no tiene lector de pantalla, el asistente habla con la voz de
   Windows. En la carpeta NVDA está el instalador de NVDA: se puede usar sin
   instalarlo, eligiendo "Continuar ejecutando".
6. Para quitarlo, borra la carpeta.

English
1. Open AsistenteVoz.exe with Enter.
2. If "Windows protected your PC" appears: press Tab until "More info" and Enter;
   then Tab until "Run anyway" and Enter.
3. The first time it asks for the language: Español, press 1. English, press 2.
   Then the tutorial with the basic commands opens.
4. Your data (settings, schedule and log) stays in the "datos" folder of the USB
   drive. Nothing is left on the computer.
5. If the computer has no screen reader, the assistant talks with the Windows
   voice. The NVDA folder has the NVDA installer: you can use it without
   installing it, by choosing "Continue running".
6. To remove it, delete the folder.

Licencia / License: GPL 2 or later (COPYING). NVDA: GPL 2 or later (NVDA\\licencia-NVDA.txt).
"""


def armar_portable(v):
    """dist\\AsistenteVoz-VERSION-portable y su .zip, a partir del programa armado."""
    carpeta = SALIDA / f"AsistenteVoz-{v}-portable"
    if carpeta.exists():
        shutil.rmtree(carpeta)  # solo la carpeta portable que armó este mismo programa
    shutil.copytree(PROGRAMA, carpeta, ignore=shutil.ignore_patterns("datos", "__pycache__"))
    (carpeta / "portable.ini").write_text(PORTABLE_INI.format(v=v), encoding="utf-8-sig")
    (carpeta / "LEEME.txt").write_text(LEEME_PORTABLE.format(v=v), encoding="utf-8-sig")
    nvda = carpeta / "NVDA"
    nvda.mkdir()
    instaladores = sorted(NVDA.glob("nvda_*.exe"))
    if instaladores:
        shutil.copy2(instaladores[-1], nvda / instaladores[-1].name)
    else:
        print("Atención: no está el instalador de NVDA en construccion\\nvda; la carpeta NVDA va sin él.")
    shutil.copy2(PROYECTO / "licencias" / "NVDA-licencia-GPL-2-o-posterior.txt", nvda / "licencia-NVDA.txt")
    revisar_prohibidos(carpeta)
    archivo_zip = SALIDA / f"AsistenteVoz-{v}-portable.zip"
    if archivo_zip.exists():
        archivo_zip.unlink()
    with zipfile.ZipFile(archivo_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for ruta in sorted(carpeta.rglob("*")):
            if ruta.is_file():
                z.write(ruta, ruta.relative_to(SALIDA))
    return carpeta, archivo_zip


def main():
    p = argparse.ArgumentParser(description="Arma el instalador para Windows")
    p.add_argument("--iscc", help="ruta de ISCC.exe de Inno Setup")
    p.add_argument("--solo-instalador", action="store_true",
                   help="no volver a correr PyInstaller (usa construccion\\dist)")
    p.add_argument("--portable", action="store_true",
                   help="armar también la versión portable (carpeta y .zip en dist)")
    p.add_argument("--solo-portable", action="store_true",
                   help="armar solo la versión portable, sin compilar el instalador")
    args = p.parse_args()
    v = version()
    print(f"Versión {v}")
    escribir_version_windows(v)
    crear_icono()
    if not args.solo_instalador:
        pyinstaller()
    copiar_datos()
    revisar_prohibidos()
    preparar_textos()
    print(f"Programa listo en {PROGRAMA}")
    if args.portable or args.solo_portable:
        preparar_nvda()
        carpeta, archivo_zip = armar_portable(v)
        print(f"Versión portable lista: {carpeta}")
        print(f"Zip: {archivo_zip} ({archivo_zip.stat().st_size / 1_000_000:.0f} MB)")
        if args.solo_portable:
            return 0
    iscc = buscar_iscc(args.iscc)
    if not iscc:
        print("Atención: no encontré Inno Setup (ISCC.exe). El programa quedó armado, "
              "pero falta compilar el instalador.")
        return 1
    nvda_exe = preparar_nvda()
    if not (NVDA / "nvdaControllerClient.dll").exists():
        print("Atención: falta nvdaControllerClient.dll; no se puede compilar el instalador.")
        return 1
    print(f"Instalador listo: {compilar_instalador(iscc, v, nvda_exe)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
