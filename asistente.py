"""Asistente de voz accesible - version 0.1 (prototipo).

Partes del programa:
  1. Hablar:   dice textos por NVDA; si NVDA no esta, usa la voz de Windows.
  2. Escuchar: graba del microfono hasta que la persona deja de hablar (Vosk, sin internet).
  3. Entender: busca en el texto una orden conocida.
  4. Actuar:   ejecuta la orden.

Uso:
  python asistente.py           modo voz: Enter para hablar.
  python asistente.py --texto   modo texto: se escribe la orden en vez de decirla
                                (sirve para probar sin microfono).
"""

import ctypes
import datetime
import json
import os
import queue
import subprocess
import sys
import time
import unicodedata
import winsound
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
MODELO = CARPETA / "modelos" / "vosk-model-small-es-0.42"
DLL_NVDA = CARPETA / "lib" / "nvdaControllerClient.dll"
REGISTRO = CARPETA / "asistente.log"

FRECUENCIA = 16000          # muestras por segundo que espera el modelo de Vosk
MAX_SEGUNDOS_ESCUCHA = 15   # tope por si nunca hay silencio

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BRAVE = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"


def anotar(texto):
    """Guarda lo que pasa en asistente.log (no se imprime en pantalla para que
    NVDA no lo lea dos veces)."""
    hora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(f"[{hora}] {texto}\n")


# ---------------------------------------------------------------- 1. HABLAR

class Voz:
    """Habla por NVDA si esta abierto; si no, con la voz de Windows (SAPI)."""

    def __init__(self):
        self.nvda = None
        self.sapi = None
        try:
            dll = ctypes.windll.LoadLibrary(str(DLL_NVDA))
            dll.nvdaController_speakText.argtypes = [ctypes.c_wchar_p]
            self.nvda = dll
        except OSError:
            anotar("No se pudo cargar nvdaControllerClient.dll")

    def _nvda_activo(self):
        return self.nvda is not None and self.nvda.nvdaController_testIfRunning() == 0

    def _voz_windows(self):
        if self.sapi is None:
            import win32com.client
            self.sapi = win32com.client.Dispatch("SAPI.SpVoice")
            # Elegir una voz en espanol si hay alguna instalada.
            for v in self.sapi.GetVoices():
                if "spanish" in v.GetDescription().lower() or "espa" in v.GetDescription().lower():
                    self.sapi.Voice = v
                    break
        return self.sapi

    def decir(self, texto):
        anotar(f"DICE: {texto}")
        if self._nvda_activo():
            self.nvda.nvdaController_speakText(texto)
            # NVDA habla en segundo plano; esperamos un poco para no pisarlo.
            time.sleep(min(0.08 * len(texto), 6))
        else:
            self._voz_windows().Speak(texto)

    def callar(self):
        if self._nvda_activo():
            self.nvda.nvdaController_cancelSpeech()


# -------------------------------------------------------------- 2. ESCUCHAR

class Oido:
    """Graba del microfono y transcribe con Vosk, sin internet."""

    def __init__(self):
        from vosk import Model, SetLogLevel
        SetLogLevel(-1)
        self.modelo = Model(str(MODELO))

    def escuchar(self):
        import sounddevice as sd
        from vosk import KaldiRecognizer

        reconocedor = KaldiRecognizer(self.modelo, FRECUENCIA)
        audio = queue.Queue()

        def recibir(datos, cuadros, tiempo, estado):
            audio.put(bytes(datos))

        winsound.Beep(880, 150)  # pitido: empieza a escuchar
        texto = ""
        inicio = time.time()
        with sd.RawInputStream(samplerate=FRECUENCIA, blocksize=8000, dtype="int16",
                               channels=1, callback=recibir):
            while time.time() - inicio < MAX_SEGUNDOS_ESCUCHA:
                try:
                    trozo = audio.get(timeout=0.5)
                except queue.Empty:
                    continue
                # AcceptWaveform devuelve True cuando detecta un silencio al final de una frase.
                if reconocedor.AcceptWaveform(trozo):
                    texto = json.loads(reconocedor.Result()).get("text", "")
                    if texto:
                        break
            if not texto:
                texto = json.loads(reconocedor.FinalResult()).get("text", "")
        winsound.Beep(440, 150)  # pitido: termino de escuchar
        return texto.strip()


# -------------------------------------------------------------- 3. ENTENDER

def normalizar(texto):
    """Minusculas, sin tildes y sin signos, para comparar facil."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = "".join(c if c.isalnum() or c == " " else " " for c in texto)
    return " ".join(texto.split())


# Cada orden tiene palabras que la reconocen. Se incluyen formas en que
# Vosk suele escribir mal algunas palabras (por ejemplo "crom" por "Chrome").
ORDENES = [
    ("salir", [["salir"], ["adios"], ["terminar"]]),
    ("hora", [["que", "hora"], ["hora", "es"]]),
    ("bloc", [["abre", "notas"], ["abrir", "notas"], ["abre", "bloc"], ["abre", "block"]]),
    ("explorador", [["abre", "explorador"], ["abrir", "explorador"]]),
    ("chrome", [["abre", "chrome"], ["abre", "crom"], ["abre", "cromo"], ["abre", "crome"],
                ["abrir", "chrome"], ["abre", "krom"]]),
    ("brave", [["abre", "brave"], ["abre", "breve"], ["abre", "brei"], ["abre", "braid"],
               ["abre", "bray"], ["abrir", "brave"]]),
]


def entender(texto):
    """Devuelve el nombre de la orden, o None si no es una orden conocida."""
    palabras = normalizar(texto).split()
    for nombre, combinaciones in ORDENES:
        for combinacion in combinaciones:
            if all(p in palabras for p in combinacion):
                return nombre
    return None


# ---------------------------------------------------------------- 4. ACTUAR

def abrir_programa(ruta, nombre, voz):
    if ruta.endswith(".exe") and os.path.isabs(ruta) and not os.path.exists(ruta):
        voz.decir(f"No encontre {nombre} en este equipo.")
        return
    subprocess.Popen([ruta])
    voz.decir(f"Abriendo {nombre}.")


def decir_hora(voz):
    ahora = datetime.datetime.now()
    minutos = "en punto" if ahora.minute == 0 else f"con {ahora.minute} minutos"
    voz.decir(f"Son las {ahora.hour} horas {minutos}.")


def actuar(orden, voz):
    """Ejecuta la orden. Devuelve False si hay que salir."""
    if orden == "salir":
        voz.decir("Hasta luego.")
        return False
    if orden == "hora":
        decir_hora(voz)
    elif orden == "bloc":
        abrir_programa("notepad.exe", "el bloc de notas", voz)
    elif orden == "explorador":
        abrir_programa("explorer.exe", "el explorador", voz)
    elif orden == "chrome":
        abrir_programa(CHROME, "Chrome", voz)
    elif orden == "brave":
        abrir_programa(BRAVE, "Brave", voz)
    return True


# ------------------------------------------------------------- PROGRAMA

def principal():
    modo_texto = "--texto" in sys.argv
    voz = Voz()
    anotar("---- inicio ----")

    oido = None
    if not modo_texto:
        try:
            oido = Oido()
        except Exception as e:
            anotar(f"Error al cargar el modelo de voz: {e}")
            voz.decir("No pude cargar el reconocimiento de voz. Revisa la carpeta modelos.")
            return

    if modo_texto:
        voz.decir("Asistente listo, modo texto. Escribe una orden y aprieta Enter.")
    else:
        voz.decir("Asistente listo. Aprieta Enter y habla.")

    seguir = True
    while seguir:
        try:
            escrito = input()
        except (EOFError, KeyboardInterrupt):
            break

        if modo_texto:
            texto = escrito.replace("﻿", "").strip()
        else:
            voz.callar()
            try:
                texto = oido.escuchar()
            except Exception as e:
                anotar(f"Error del microfono: {e}")
                voz.decir("No pude usar el microfono.")
                continue

        anotar(f"ESCUCHO: {texto!r}")
        if not texto:
            voz.decir("No escuche nada. Aprieta Enter para intentar de nuevo.")
            continue

        voz.decir(f"Dijiste: {texto}")
        orden = entender(texto)
        anotar(f"ORDEN: {orden}")
        if orden:
            seguir = actuar(orden, voz)

    anotar("---- fin ----")


if __name__ == "__main__":
    principal()
