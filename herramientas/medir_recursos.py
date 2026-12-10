# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Mide los recursos de Kuruf (nuevo en 0.2.10).

Arranca una copia de Kuruf en modo normal (bandeja, ventanas, núcleo), pero sin
gancho de teclado, sin voz y sin sonidos, con una carpeta de datos propia, para
no molestar a la copia de Kuruf que esté abierta. Mide:

  - tiempo de arranque hasta "Kuruf listo";
  - memoria en reposo (a los 20 segundos);
  - uso del procesador en reposo (30 segundos);
  - memoria mientras escucha (3 segundos con el micrófono abierto).

Uso (desde la carpeta del proyecto):
  .venv\\Scripts\\python.exe herramientas\\medir_recursos.py [--liviano] [--salida archivo.json]

Escribe el resultado en pantalla y, si se pide, en un archivo JSON.
"""

import time

INICIO = time.perf_counter()

import argparse  # noqa: E402
import ctypes  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class _MEMORIA(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t)]


def memoria():
    """(memoria en uso, memoria privada) en MB."""
    if sys.platform != "win32":
        with open("/proc/self/status", encoding="ascii") as f:
            datos = dict(linea.split(":", 1) for linea in f if ":" in linea)
        rss = int(datos["VmRSS"].split()[0]) / 1024
        return round(rss, 1), round(rss, 1)
    m = _MEMORIA()
    m.cb = ctypes.sizeof(m)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(m), m.cb)
    return round(m.WorkingSetSize / 2**20, 1), round(m.PrivateUsage / 2**20, 1)


def tiempo_cpu():
    t = os.times()
    return t.user + t.system


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--liviano", action="store_true", help="con el modo liviano activado")
    p.add_argument("--mantener", action="store_true", help="con el reconocimiento siempre cargado")
    p.add_argument("--salida", help="archivo JSON para el resultado")
    p.add_argument("--reposo", type=float, default=30.0, help="segundos para medir el procesador")
    args = p.parse_args()

    datos = Path(tempfile.mkdtemp(prefix="kuruf-medir-"))
    os.environ["ASISTENTE_DATOS"] = str(datos)
    lineas = ["[perfil]", "tipo_equipo = personal", "[tutorial]", "mostrar_al_iniciar = no",
              "[general]", "saludo = no", "[actualizaciones]", "automaticas = no"]
    lineas += ["[rendimiento]", f"liviano = {'si' if args.liviano else 'no'}",
               f"mantener_reconocimiento = {'si' if args.mantener else 'no'}"]
    (datos / "config.ini").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    from asistente import bandeja, principal, sonidos, voz

    class GanchoQuieto:  # no toca el teclado: la otra copia de Kuruf sigue con el suyo
        def iniciar(self):
            return True

        def detener(self):
            pass

    bandeja.crear_gancho = lambda *a, **k: GanchoQuieto()
    voz.Voz.decir = lambda self, texto, recordar=True: None
    voz.Voz.callar = lambda self: None
    sonidos.Sonidos.tocar = lambda self, *a, **k: None
    principal.ya_esta_abierto = lambda: False

    resultado = {"version": __import__("asistente").VERSION, "liviano": args.liviano,
                 "mantener": args.mantener}

    def medir(app):
        nucleo = app.nucleo
        nucleo.saludo_dicho.wait(120)
        resultado["arranque_s"] = round(time.perf_counter() - INICIO, 2)
        time.sleep(20)
        resultado["reposo_mb"], resultado["reposo_privada_mb"] = memoria()
        cpu, reloj = tiempo_cpu(), time.perf_counter()
        time.sleep(args.reposo)
        usado = (tiempo_cpu() - cpu) / (time.perf_counter() - reloj) * 100
        resultado["cpu_reposo_pct"] = round(usado, 3)
        resultado["cpu_reposo_ms"] = round((tiempo_cpu() - cpu) * 1000)
        resultado["hilos_reposo"] = sorted(h.name for h in threading.enumerate())
        nucleo.enviar("tecla", "empezar")
        time.sleep(3)
        resultado["escuchando_mb"], resultado["escuchando_privada_mb"] = memoria()
        resultado["escucho"] = bool(getattr(nucleo.oido, "escuchando", False))
        nucleo.enviar("tecla", "abortar")
        time.sleep(1)
        import wx

        wx.CallAfter(app.salir)

    original = bandeja.AppAsistente.OnInit

    def al_iniciar(self):
        r = original(self)
        threading.Thread(target=medir, args=(self,), daemon=True).start()
        return r

    bandeja.AppAsistente.OnInit = al_iniciar
    principal.main([])
    texto = json.dumps(resultado, ensure_ascii=False, indent=1)
    print(texto)
    if args.salida:
        Path(args.salida).write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    main()
