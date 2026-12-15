# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de la versión 0.2.10 (version-0.2.10.md): micrófono general, bajar el
volumen al escuchar, lugares del sistema, diálogos, ahorro de recursos y la interfaz
para Kuruf Agent.

Ninguna prueba aprieta teclas: los botones se aprietan con UI Automation en una
ventana de prueba propia (pruebas/ventana_botones.py), que se abre sin tomar el foco.
El volumen solo se cambia en un proceso de prueba propio.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import DATOS, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import (VERSION, atenuar, cambio_rapido, conector, dialogos, escuchar, lugares,  # noqa: E402
                       sistema, textos)
from asistente.configuracion import PROYECTO, Configuracion  # noqa: E402
from asistente.entender import Entendedor  # noqa: E402

EN_WINDOWS = sys.platform == "win32"
PYTHON = sys.executable


def nucleo_que_anota(ajustes=None):
    n = nuevo_nucleo(ajustes)
    n.enviados = []
    n.enviar = lambda tipo, dato=None: n.enviados.append((tipo, dato))
    return n


def dichos(n):
    return n.voz.dichos + [d for tipo, d in getattr(n, "enviados", []) if tipo == "decir"]


# ================================================================ versión y documentos

class PruebaVersion(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 10))  # 0.2.11 sube la versión
        self.assertGreater(tuple(map(int, VERSION.split("."))), (0, 2, 9))

    def test_notas_de_la_version(self):
        texto = (PROYECTO / "version-0.2.10.md").read_text(encoding="utf-8")
        for palabra in ("micrófono", "volumen", "lugares.ini", "diálogo", "liviano", "Antes", "Después"):
            self.assertIn(palabra, texto)

    def test_arquitectura_kuruf_agent_y_licencia(self):
        texto = (PROYECTO / "arquitectura.md").read_text(encoding="utf-8")
        self.assertIn("Kuruf Agent", texto)
        self.assertIn("conector.py", texto)
        self.assertIn("GPL", texto)
        self.assertIn("abogado", texto)

    def test_lugares_ini_en_los_paquetes(self):
        for archivo in ("construir_windows.py", "construir_deb.py"):
            self.assertIn('"lugares.ini"', (PROYECTO / "empaquetar" / archivo).read_text(encoding="utf-8"))

    def test_textos_nuevos_en_los_dos_idiomas(self):
        claves = ["rapido.microfono_general_no", "ayuda.novedades_0210", "dialogo.peligro", "dialogo.apretado",
                  "lugar.lista", "config.atenuar", "config.liviano", "config.mantener_reconocimiento",
                  "tutorial.paso_lugares", "tutorial.paso_dialogos", "tutorial.paso_volumen",
                  "desc.atenuar", "desc.liviano", "servicio.liviano", "dialogo.responde_a_kuruf"]
        for idioma in ("es", "en"):
            tabla = textos._tabla(idioma)
            for clave in claves:
                self.assertIn(clave, tabla, f"{clave} ({idioma})")

    def test_ordenes_nuevas_en_los_dos_idiomas(self):
        for archivo in ("ordenes.ini", "ordenes_en.ini"):
            claves = {o.clave for o in Entendedor(PROYECTO / archivo).ordenes}
            for clave in ("lugar", "dialogo_aceptar", "dialogo_si", "dialogo_no", "dialogo_cancelar",
                          "dialogo_cerrar", "dialogo_clic", "dialogo_botones"):
                self.assertIn(clave, claves, f"{clave} en {archivo}")

    def test_configuracion_nueva_y_valores_de_fabrica(self):
        c = Configuracion(Path(DATOS) / "config-0210.ini")
        self.assertTrue(c.get("sonido", "atenuar"))
        self.assertEqual(c.get("sonido", "atenuar_porcentaje"), "20")
        self.assertFalse(c.get("rendimiento", "liviano"))
        self.assertFalse(c.get("rendimiento", "mantener_reconocimiento"))


# ================================================================ 1. micrófono general

MICS = [("{m1}", "Varios micrófonos (Realtek(R) Audio)"), ("{m2}", "Micrófono (USB Audio Device)")]
MICS_KURUF = ["Varios micrófonos (Realtek(R) Au", "Micrófono (USB Audio Device)"]


class MedidorQueOye:
    def __init__(self, nombre=""):
        self.nombre, self.maximo = nombre, 0.0

    def reiniciar_maximo(self):
        self.maximo = 0.3

    def abrir(self):
        self.maximo = 0.3
        return True

    def cerrar(self):
        pass


class PruebaMicrofonoGeneral(unittest.TestCase):
    def setUp(self):
        textos.usar("es")
        self.n = nucleo_que_anota({("microfono", "nombre"): MICS_KURUF[0]})
        self.defecto = MICS[0]
        self.cambios = []
        self.falla_windows = False
        parches = [
            mock.patch.object(sistema, "dispositivos", side_effect=lambda flujo: list(MICS)),
            mock.patch.object(sistema, "predeterminado", side_effect=lambda flujo: self.defecto),
            mock.patch.object(sistema, "cambiar_predeterminado", side_effect=self._cambiar),
            mock.patch("asistente.escuchar.listar_microfonos", return_value=list(MICS_KURUF)),
            mock.patch("asistente.microfono.Medidor", MedidorQueOye),
            mock.patch.object(cambio_rapido, "SEGUNDOS_MEDIR", 0.01),
            mock.patch.object(threading.Thread, "start", lambda hilo: hilo.run()),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)

    def _cambiar(self, ident):
        self.cambios.append(ident)
        if not self.falla_windows:
            self.defecto = next(m for m in MICS if m[0] == ident)

    def test_control_m_cambia_tambien_el_de_windows(self):
        self.assertEqual(self.n.cambio_rapido().microfono(1), 2)
        self.assertEqual(self.cambios, ["{m2}"])  # el predeterminado de Windows (los tres usos)
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])
        self.assertFalse(any("Windows no lo dejó" in d for d in dichos(self.n)))

    def test_shift_m_vuelve_y_tambien_en_windows(self):
        self.n.cambio_rapido().microfono(1)
        self.n.cambio_rapido().microfono(-1)
        self.assertEqual(self.cambios, ["{m2}", "{m1}"])
        self.assertEqual(self.defecto[0], "{m1}")

    def test_si_windows_no_cambia_se_queda_y_avisa(self):
        self.falla_windows = True
        self.assertEqual(self.n.cambio_rapido().microfono(1), 2)
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])  # no salta solo
        aviso = [d for d in dichos(self.n) if "Windows no lo dejó" in d]
        self.assertEqual(len(aviso), 1)
        self.assertIn("Control derecho más M", aviso[0])

    def test_error_de_windows_no_cierra_kuruf(self):
        with mock.patch.object(sistema, "cambiar_predeterminado", side_effect=OSError("COM")):
            self.assertEqual(self.n.cambio_rapido().microfono(1), 2)
        self.assertTrue(any("Windows no lo dejó" in d for d in dichos(self.n)))

    def test_la_ayuda_avisa_de_los_programas_con_microfono_fijo(self):
        texto = self.n.acciones.recomendaciones_0210("Control derecho")
        for nombre in ("NVDA", "Zoom", "OBS"):
            self.assertIn(nombre, texto)


WPCTL = """PipeWire 'pipewire-0' [1.0.5, panky@debian, cookie:1]
 └─ Clients:
        31. pipewire                            [1.0.5, panky@debian, pid:1203]

Audio
 ├─ Devices:
 │      42. Built-in Audio                      [alsa]
 │
 ├─ Sinks:
 │  *   46. Built-in Audio Analog Stereo        [vol: 0.40]
 │      51. HDMI / DisplayPort                  [vol: 1.00]
 │
 ├─ Sink endpoints:
 │
 ├─ Sources:
 │      47. Built-in Audio Analog Stereo        [vol: 1.00]
 │  *   55. USB Microphone Mono                 [vol: 0.80]
 │
 └─ Streams:

Video
 ├─ Sources:
 │  *   60. Webcam                              [V4L2]
"""


class PruebaLinuxWpctl(unittest.TestCase):
    def test_lee_salidas_y_microfonos(self):
        d = sistema.leer_wpctl_status(WPCTL)
        self.assertEqual(d["salida"], [("46", "Built-in Audio Analog Stereo", True),
                                       ("51", "HDMI / DisplayPort", False)])
        self.assertEqual(d["entrada"], [("47", "Built-in Audio Analog Stereo", False),
                                        ("55", "USB Microphone Mono", True)])  # la cámara (Video) no

    def test_sin_pactl_usa_wpctl(self):
        llamadas = []

        def correr(comando, tiempo=20, entrada=None):
            llamadas.append(comando)
            return 0, WPCTL

        existe = {"wpctl": "/usr/bin/wpctl"}
        with mock.patch.object(sistema.shutil, "which", side_effect=existe.get), \
                mock.patch.object(sistema, "_correr", side_effect=correr):
            self.assertEqual(sistema._dispositivos_linux(sistema.ENTRADA)[1], ("55", "USB Microphone Mono"))
            self.assertEqual(sistema._predeterminado_linux(sistema.ENTRADA), ("55", "USB Microphone Mono"))
            sistema._cambiar_predeterminado_linux("47")
        self.assertIn(["wpctl", "set-default", "47"], llamadas)

    def test_con_pactl_sigue_igual(self):
        llamadas = []

        def correr(comando, tiempo=20, entrada=None):
            llamadas.append(comando)
            if comando[:3] == ["pactl", "list", "sources"]:
                return 0, "Name: alsa_input.usb\nDescription: USB\n"
            return 0, "Name: alsa_output.pci\nDescription: Parlantes\n"

        with mock.patch.object(sistema.shutil, "which", return_value="/usr/bin/pactl"), \
                mock.patch.object(sistema, "_correr", side_effect=correr):
            sistema._cambiar_predeterminado_linux("alsa_input.usb")
        self.assertIn(["pactl", "set-default-source", "alsa_input.usb"], llamadas)

    def test_sin_ninguno_no_disponible(self):
        with mock.patch.object(sistema.shutil, "which", return_value=None):
            with self.assertRaises(sistema.NoDisponible):
                sistema._dispositivos_linux(sistema.SALIDA)


# ================================================================ 2. bajar el volumen

class SistemaFalso:
    """Programas con su volumen (0 a 100), como si sonaran."""

    def __init__(self):
        self.volumenes = {"1|brave.exe": 100, "2|spotify.exe": 60}
        self.llamadas = []

    def bajar(self, porcentaje):
        self.llamadas.append(("bajar", porcentaje))
        bajados = {}
        for clave, v in self.volumenes.items():
            puesto = round(v * porcentaje / 100)
            self.volumenes[clave] = puesto
            bajados[clave] = (v, puesto)
        return bajados

    def subir(self, bajados):
        self.llamadas.append(("subir", dict(bajados)))
        for clave, (original, puesto) in bajados.items():
            if clave in self.volumenes and self.volumenes[clave] == puesto:
                self.volumenes[clave] = original
        return {}


class PruebaReglasDelVolumen(unittest.TestCase):
    def test_baja_al_porcentaje_del_volumen_de_cada_programa(self):
        self.assertEqual(atenuar.nivel_bajado(1.0, 20), 0.2)
        self.assertEqual(atenuar.nivel_bajado(0.5, 20), 0.1)
        self.assertEqual(atenuar.nivel_bajado(0.8, 50), 0.4)

    def test_no_baja_nvda_ni_kuruf_ni_el_sistema(self):
        for nombre in (r"C:\Program Files (x86)\NVDA\nvda.exe", "nvda_slave.exe", "Kuruf.exe", "orca",
                       "speech-dispatcher", "sd_espeak-ng"):
            self.assertTrue(atenuar.no_bajar(nombre, 1234, propio=1), nombre)
        self.assertTrue(atenuar.no_bajar("", 0, propio=1))           # sonidos del sistema
        self.assertTrue(atenuar.no_bajar("python.exe", 77, propio=77))  # Kuruf mismo (sus sonidos)
        self.assertFalse(atenuar.no_bajar(r"C:\x\brave.exe", 1234, propio=1))
        self.assertFalse(atenuar.no_bajar("spotify.exe", 1234, propio=1))

    def test_si_la_persona_cambio_el_volumen_no_se_toca(self):
        self.assertTrue(atenuar.se_puede_subir(0.2, 0.2))
        self.assertFalse(atenuar.se_puede_subir(0.7, 0.2))

    def test_lee_los_programas_de_pactl(self):
        texto = """Sink Input #57
\tDriver: protocol-native.c
\tCorked: no
\tVolume: front-left: 52428 /  80% / -5,81 dB,   front-right: 52428 /  80% / -5,81 dB
\tProperties:
\t\tapplication.name = "Firefox"
\t\tapplication.process.id = "4321"
\t\tapplication.process.binary = "firefox-esr"
Sink Input #58
\tCorked: yes
\tVolume: mono: 65536 / 100% / 0,00 dB
\tProperties:
\t\tapplication.process.id = "999"
\t\tapplication.process.binary = "speech-dispatcher"
"""
        lista = atenuar.leer_sink_inputs(texto)
        self.assertEqual(lista[0], {"id": "57", "volumen": 80, "pid": 4321, "programa": "firefox-esr",
                                    "corriendo": True})
        self.assertFalse(lista[1]["corriendo"])
        self.assertTrue(atenuar.no_bajar(lista[1]["programa"], lista[1]["pid"], propio=1))


class PruebaAtenuador(unittest.TestCase):
    def setUp(self):
        self.carpeta = Path(tempfile.mkdtemp())
        self.config = Configuracion(self.carpeta / "config.ini")
        self.sis = SistemaFalso()
        self.a = atenuar.Atenuador(self.config, self.carpeta, self.sis)

    def test_baja_y_vuelve_al_soltar(self):
        self.a.bajar()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes, {"1|brave.exe": 20, "2|spotify.exe": 12})
        self.assertTrue((self.carpeta / atenuar.ARCHIVO).exists())  # protección anotada
        self.a.subir()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes, {"1|brave.exe": 100, "2|spotify.exe": 60})
        self.assertFalse((self.carpeta / atenuar.ARCHIVO).exists())

    def test_cuanto_baja_se_configura(self):
        self.config.set("sonido", "atenuar_porcentaje", "50")
        self.a.bajar()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 50)
        self.a.subir()
        self.a.esperar()

    def test_desactivado_no_toca_nada(self):
        self.config.set("sonido", "atenuar", False)
        self.a.bajar()
        self.a.subir()
        self.a.esperar()
        self.assertEqual(self.sis.llamadas, [])

    def test_anidado_sube_cuando_terminan_todos(self):
        self.a.bajar()  # escuchar
        self.a.bajar()  # y probar el micrófono a la vez
        self.a.esperar()
        self.a.subir()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 20)
        self.a.subir()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 100)
        self.assertEqual([l[0] for l in self.sis.llamadas], ["bajar", "subir"])

    def test_si_la_persona_lo_cambio_se_respeta(self):
        self.a.bajar()
        self.a.esperar()
        self.sis.volumenes["2|spotify.exe"] = 45  # lo subió a mano mientras hablaba
        self.a.subir()
        self.a.esperar()
        self.assertEqual(self.sis.volumenes, {"1|brave.exe": 100, "2|spotify.exe": 45})

    def test_seguro_devuelve_el_volumen_si_nunca_se_suelta(self):
        with mock.patch.object(atenuar, "SEGURO_SEGUNDOS", 0.1):
            self.a.bajar()
            time.sleep(0.4)
            self.a.esperar()
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 100)

    def test_si_kuruf_se_cerro_escuchando_devuelve_al_abrir(self):
        (self.carpeta / atenuar.ARCHIVO).write_text(json.dumps(
            {"bajados": {"1|brave.exe": [100, 20]}}), encoding="utf-8")
        self.sis.volumenes["1|brave.exe"] = 20
        nuevo = atenuar.Atenuador(self.config, self.carpeta, self.sis)
        self.assertEqual(nuevo.recuperar(), 1)
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 100)
        self.assertFalse((self.carpeta / atenuar.ARCHIVO).exists())

    def test_al_cerrar_devuelve(self):
        self.a.bajar()
        self.a.esperar()
        self.a.al_cerrar()  # atexit
        self.assertEqual(self.sis.volumenes["1|brave.exe"], 100)

    def test_archivo_danado_no_cierra_kuruf(self):
        (self.carpeta / atenuar.ARCHIVO).write_text("{no es json", encoding="utf-8")
        self.assertEqual(self.a.recuperar(), 0)


class SonidoDevice:
    """sounddevice falso: el micrófono "graba" sin hacer nada."""

    class RawInputStream:
        def __init__(self, **datos):
            self.datos = datos

        def start(self):
            pass

        def stop(self):
            pass

        def close(self):
            pass

    @staticmethod
    def query_devices(*a, **k):
        return {"default_samplerate": 16000, "hostapi": 0, "max_input_channels": 1, "name": "x"}


class PruebaEscucharBajaElVolumen(unittest.TestCase):
    def test_el_oido_avisa_al_abrir_y_al_cerrar(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        oido.modelo = object()
        avisos = []
        oido.al_abrir, oido.al_cerrar = (lambda: avisos.append("abrir")), (lambda: avisos.append("cerrar"))
        with mock.patch.dict(sys.modules, {"sounddevice": SonidoDevice}), \
                mock.patch.object(escuchar.Oido, "_procesar", lambda self, f, c: None):
            oido.empezar("")
            oido.cancelar()
        self.assertEqual(avisos, ["abrir", "cerrar"])

    def test_el_nucleo_conecta_el_oido_con_el_atenuador(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        from asistente.nucleo import Nucleo
        from test_asistente import SonidosFalsos, VozFalsa

        n = Nucleo(config, VozFalsa(), SonidosFalsos(), oido, Entendedor(), simular=True)
        self.assertEqual(oido.al_abrir, n.atenuador.bajar)
        self.assertEqual(oido.al_cerrar, n.atenuador.subir)

    def test_probar_el_microfono_baja_y_sube(self):
        from asistente import microfono

        a = mock.Mock()
        with mock.patch.object(microfono, "Medidor", MedidorQueOye), \
                mock.patch.object(microfono, "_atenuador", return_value=a):
            microfono.prueba_hablada("", segundos=0.01, espera=0.0)
        a.bajar.assert_called_once()
        a.subir.assert_called_once()


@unittest.skipUnless(EN_WINDOWS, "solo Windows")
class PruebaVolumenDeVerdad(unittest.TestCase):
    """Baja y sube el volumen de verdad, pero SOLO de un proceso de prueba propio que toca un tono."""

    def setUp(self):
        import wave

        self.wav = Path(tempfile.mkdtemp()) / "tono.wav"
        with wave.open(str(self.wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"\x00\x00" * 8000 * 4)  # silencio: no molesta a nadie
        codigo = ("import winsound, time, sys; winsound.PlaySound(sys.argv[1], "
                  "winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP); time.sleep(8)")
        # el python del .venv lanza otro proceso: se usa el de verdad para reconocer su sesión
        python = getattr(sys, "_base_executable", PYTHON) or PYTHON
        self.proceso = subprocess.Popen([python, "-c", codigo, str(self.wav)])
        self.addCleanup(self.proceso.kill)

    def _sesion(self):
        for pid, _nombre, activa, volumen in atenuar._sesiones_windows():
            if pid == self.proceso.pid and activa:
                return volumen
            volumen.soltar()
        return None

    def test_baja_y_devuelve_solo_el_proceso_de_prueba(self):
        volumen = None
        for _ in range(30):
            volumen = self._sesion()
            if volumen is not None:
                break
            time.sleep(0.1)
        if volumen is None:
            self.skipTest("el proceso de prueba no abrió el sonido")
        with volumen:
            original = atenuar._leer_volumen(volumen)
            atenuar._poner_volumen(volumen, atenuar.nivel_bajado(original, 20))
            self.assertAlmostEqual(atenuar._leer_volumen(volumen), original * 0.2, places=2)
            atenuar._poner_volumen(volumen, original)
            self.assertAlmostEqual(atenuar._leer_volumen(volumen), original, places=2)


# ================================================================ 3. lugares del sistema

class PruebaTablaDeLugares(unittest.TestCase):
    def test_todos_los_lugares_pedidos_estan(self):
        claves = {l.clave for l in lugares.cargar()}
        for clave in ("menu_inicio", "mostrar_escritorio", "panel_control", "configuracion_sistema",
                      "explorador", "este_equipo", "documentos", "descargas", "imagenes", "musica", "videos",
                      "carpeta_escritorio", "papelera", "administrador_tareas", "notificaciones", "sonido", "red",
                      "bluetooth", "pantalla", "accesibilidad", "impresoras", "fecha_hora",
                      "programas_instalados", "actualizaciones_sistema", "informacion_sistema",
                      "simbolo_sistema", "powershell"):
            self.assertIn(clave, claves)

    def test_cada_lugar_tiene_windows_cinnamon_xfce_y_nombres(self):
        for lugar in lugares.cargar():
            for sistema_ in ("windows", "cinnamon", "xfce"):
                self.assertTrue(lugar.acciones.get(sistema_), f"{lugar.clave} sin {sistema_}")
            self.assertTrue(lugar.nombres["es"] and lugar.nombres["en"], lugar.clave)

    def test_nunca_como_administrador(self):
        texto = lugares.ARCHIVO.read_text(encoding="utf-8").lower()
        for prohibido in ("runas", "sudo", "pkexec", "gksu", "-verb"):
            self.assertNotIn(prohibido, texto.split("# nunca se abre nada como administrador.")[1])

    def test_busca_sin_importar_articulos_ni_tildes(self):
        for dicho, clave in (("la configuración del sonido", "sonido"), ("configuracion de sonido", "sonido"),
                             ("el Panel de Control", "panel_control"), ("la papelera de reciclaje", "papelera"),
                             ("el administrador de tareas", "administrador_tareas"),
                             ("programas instalados", "programas_instalados"), ("este equipo", "este_equipo")):
            self.assertEqual(lugares.buscar(dicho, "es").clave, clave, dicho)
        self.assertEqual(lugares.buscar("control panel", "en").clave, "panel_control")
        self.assertIsNone(lugares.buscar("la luna", "es"))

    def test_verbos(self):
        self.assertEqual(lugares.separar_verbo("ve a la papelera"), "la papelera")
        self.assertEqual(lugares.separar_verbo("Muéstrame las descargas"), "las descargas")
        self.assertEqual(lugares.separar_verbo("go to downloads"), "downloads")
        self.assertIsNone(lugares.separar_verbo("qué hora es"))
        self.assertTrue(lugares.es_pedido("ir a descargas", "es"))
        self.assertFalse(lugares.es_pedido("ir a dormir", "es"))


class PruebaLugaresEnLinux(unittest.TestCase):
    def lugar(self, clave):
        return next(l for l in lugares.cargar() if l.clave == clave)

    def test_panel_de_control_en_cinnamon_lo_dice_y_abre_la_configuracion(self):
        plan = lugares.planear(self.lugar("panel_control"), "es", "cinnamon", existe=lambda p: True)
        self.assertEqual((plan.tipo, plan.dato), ("programa", ["cinnamon-settings"]))
        self.assertEqual(plan.nota, "En Linux no hay panel de control; abro la configuración del sistema.")

    def test_xfce_usa_sus_programas(self):
        plan = lugares.planear(self.lugar("administrador_tareas"), "es", "xfce",
                               existe=lambda p: p == "xfce4-taskmanager")
        self.assertEqual(plan.dato, ["xfce4-taskmanager"])
        plan = lugares.planear(self.lugar("panel_control"), "en", "xfce", existe=lambda p: True)
        self.assertEqual(plan.nota, "Linux has no Control Panel; I'm opening the system settings.")

    def test_usa_el_primer_programa_instalado(self):
        plan = lugares.planear(self.lugar("papelera"), "es", "cinnamon", existe=lambda p: p == "nautilus")
        self.assertEqual(plan.dato, ["nautilus", "trash:///"])

    def test_si_falta_el_programa_lo_dice(self):
        plan = lugares.planear(self.lugar("sonido"), "es", "xfce", existe=lambda p: False)
        self.assertEqual(plan.tipo, "falta")
        plan = lugares.planear(self.lugar("menu_inicio"), "es", "cinnamon", existe=lambda p: False)
        self.assertEqual((plan.tipo, plan.dato), ("falta", "xdotool"))

    def test_menu_inicio_es_la_tecla_super(self):
        plan = lugares.planear(self.lugar("menu_inicio"), "es", "cinnamon", existe=lambda p: True)
        self.assertEqual((plan.tipo, plan.dato), ("teclas", "super"))

    def test_escritorio_xfce(self):
        with mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}), \
                mock.patch.object(lugares, "EN_WINDOWS", False):
            self.assertEqual(lugares.escritorio(), "xfce")
        with mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "X-Cinnamon"}), \
                mock.patch.object(lugares, "EN_WINDOWS", False):
            self.assertEqual(lugares.escritorio(), "cinnamon")


class PruebaOrdenesDeLugares(unittest.TestCase):
    def setUp(self):
        textos.usar("es")
        self.n = nucleo_que_anota()
        self.parche = mock.patch.object(lugares, "escritorio", return_value="windows")
        self.parche.start()
        self.addCleanup(self.parche.stop)

    def orden(self, texto):
        self.n.procesar_texto(texto)
        return self.n.acciones.anotado

    def test_abre_el_panel_de_control(self):
        self.assertIn(("lugar", "panel_control"), self.orden("abre el panel de control"))

    def test_variantes_ir_a_ve_a_muestrame(self):
        self.assertIn(("lugar", "papelera"), self.orden("muéstrame la papelera"))
        self.assertIn(("lugar", "sonido"), self.orden("ve a la configuración de sonido"))
        self.assertIn(("lugar", "administrador_tareas"), self.orden("abrir el administrador de tareas"))
        self.assertIn(("lugar", "menu_inicio"), self.orden("ir al menú inicio"))
        self.assertIn(("lugar", "mostrar_escritorio"), self.orden("muestra el escritorio"))

    def test_carpetas_personales_siguen_como_antes(self):
        self.n.config.set("carpetas", "personales_autorizadas", True)
        self.orden("ir a descargas")
        self.assertTrue(any(tipo == "abrir" and dato.endswith("Downloads") or "Descargas" in str(dato)
                            for tipo, dato in self.n.acciones.anotado), self.n.acciones.anotado)

    def test_abre_documentos_sigue_pidiendo_permiso(self):
        self.n.respuesta_permiso = "cancelado"
        self.n.procesar_texto("abre documentos")
        self.assertTrue(self.n.permisos_pedidos)

    def test_abre_configuracion_sigue_abriendo_la_de_kuruf(self):
        self.n.procesar_texto("abre configuración")
        self.assertIn(("configuracion", ""), self.n.acciones.anotado)
        self.assertFalse(any(tipo == "lugar" for tipo, _ in self.n.acciones.anotado))

    def test_configuracion_de_windows(self):
        self.assertIn(("lugar", "configuracion_sistema"), self.orden("abre la configuración de windows"))

    def test_que_lugares_puedo_abrir(self):
        self.n.procesar_texto("qué lugares puedo abrir")
        self.assertTrue(any("panel de control" in d and "papelera" in d for d in dichos(self.n)))

    def test_ordenes_de_antes_no_cambian(self):
        e = self.n.entendedor
        self.assertEqual(e.entender("muéstrame el tutorial").orden.clave, "tutorial")
        self.assertEqual(e.entender("muestra los resultados").orden.clave, "resultados_explorador")
        self.assertEqual(e.entender("abre brave").orden.clave, "abrir")
        self.assertEqual(e.entender("ir a descargas").orden.clave, "lugar")

    def test_en_linux_dice_la_nota(self):
        with mock.patch.object(lugares, "escritorio", return_value="cinnamon"), \
                mock.patch.object(lugares.shutil, "which", return_value="/usr/bin/x"):
            self.n.procesar_texto("abre el panel de control")
        self.assertIn("En Linux no hay panel de control; abro la configuración del sistema.", dichos(self.n))

    def test_en_ingles(self):
        textos.usar("en")
        self.addCleanup(textos.usar, "es")
        n = nuevo_nucleo()
        n.entendedor.archivo = PROYECTO / "ordenes_en.ini"
        n.entendedor._marca = None
        n.procesar_texto("go to the recycle bin")
        n.procesar_texto("open control panel")
        self.assertIn(("lugar", "papelera"), n.acciones.anotado)
        self.assertIn(("lugar", "panel_control"), n.acciones.anotado)

    def test_la_ayuda_y_el_tutorial_los_nombran(self):
        from asistente import tutorial

        self.assertIn("panel de control", self.n.acciones.recomendaciones_0210("Control derecho"))
        self.assertIn("panel de control", tutorial.texto_completo(self.n.config))


# ================================================================ 4. diálogos

def ventana(botones, titulo="Bloc de notas", texto="¿Desea guardar los cambios?", navegador=False, hwnd=111):
    return dialogos.Ventana(hwnd, titulo, "notepad.exe" if not navegador else "brave.exe", navegador,
                            [dialogos.Boton(n, tipo) for n, tipo in botones], "" if navegador else texto)


class PruebaReglasDeDialogos(unittest.TestCase):
    def test_sinonimos(self):
        bs = ventana([("Guardar", "boton"), ("No guardar", "boton"), ("Cancelar", "boton")]).botones
        self.assertEqual([b.nombre for b in dialogos.elegir_por_sinonimo(bs, "no")], ["No guardar"])
        self.assertEqual([b.nombre for b in dialogos.elegir_por_sinonimo(bs, "cancelar")], ["Cancelar"])
        self.assertEqual(dialogos.elegir_por_sinonimo(bs, "aceptar"), [])
        bs = ventana([("OK", "boton"), ("Cancel", "boton")]).botones
        self.assertEqual(dialogos.elegir_por_sinonimo(bs, "aceptar")[0].nombre, "OK")

    def test_elegir_por_nombre(self):
        bs = ventana([("Guardar", "boton"), ("Guardar como", "boton"), ("Inicio", "enlace")]).botones
        self.assertEqual([b.nombre for b in dialogos.elegir(bs, "guardar")], ["Guardar"])
        self.assertEqual([b.nombre for b in dialogos.elegir(bs, "inicio")], ["Inicio"])
        self.assertEqual([b.nombre for b in dialogos.elegir(bs, "como")], ["Guardar como"])
        self.assertEqual(dialogos.elegir(bs, "pagar"), [])

    def test_palabras_delicadas(self):
        for texto in ("Pagar ahora", "Comprar", "Eliminar", "Enviar", "Acepto los términos", "Delete",
                      "Place order", "Ejecutar como administrador", "Submit"):
            self.assertIsNotNone(dialogos.es_peligroso(texto), texto)
        for texto in ("Aceptar", "Cancelar", "Siguiente", "No guardar", "Inicio", "De acuerdo"):
            self.assertIsNone(dialogos.es_peligroso(texto), texto)

    def test_numero(self):
        self.assertEqual(dialogos.numero_pedido("el 2"), 2)
        self.assertEqual(dialogos.numero_pedido("número tres"), 3)
        self.assertIsNone(dialogos.numero_pedido("guardar"))


class PruebaOrdenesDeDialogos(unittest.TestCase):
    def setUp(self):
        textos.usar("es")
        self.n = nucleo_que_anota()
        self.ventanas = [ventana([("Guardar", "boton"), ("No guardar", "boton"), ("Cancelar", "boton")])]
        self.n.acciones.leer_ventana = lambda: self.ventanas[-1]

    def clics(self):
        return [d for t, d in self.n.acciones.anotado if t == "clic"]

    def test_no_aprieta_no_guardar(self):
        self.n.procesar_texto("no")
        self.assertEqual(self.clics(), ["No guardar"])

    def test_cancela(self):
        self.n.procesar_texto("cancela")
        self.assertEqual(self.clics(), ["Cancelar"])

    def test_acepta_sin_boton_aceptar_lo_dice(self):
        self.n.procesar_texto("acepta")
        self.assertEqual(self.clics(), [])
        self.assertTrue(any("No encontré un botón para aceptar" in d for d in dichos(self.n)))

    def test_si_y_acepta(self):
        self.ventanas.append(ventana([("Sí", "boton"), ("No", "boton")], texto="¿Reemplazar el archivo?"))
        self.n.procesar_texto("sí")
        self.n.procesar_texto("acepta")
        self.assertEqual(self.clics(), ["Sí", "Sí"])

    def test_haz_clic_en_un_boton_por_su_nombre(self):
        self.n.procesar_texto("haz clic en guardar")
        self.assertEqual(self.clics(), ["Guardar"])

    def test_palabras_sueltas_dentro_de_otra_frase_no_aprietan(self):
        for texto in ("no quiero nada", "cancela la reunión del lunes", "acepta mis disculpas"):
            self.n.procesar_texto(texto)
        self.assertEqual(self.clics(), [])

    def test_que_botones_hay(self):
        self.n.procesar_texto("qué botones hay")
        texto = dichos(self.n)[-1]
        self.assertIn("1, botón Guardar; 2, botón No guardar; 3, botón Cancelar", texto)
        self.n.procesar_texto("haz clic en el 3")
        self.assertEqual(self.clics(), ["Cancelar"])

    def test_varios_con_el_mismo_nombre_pregunta_cual(self):
        self.ventanas.append(ventana([("Responder", "boton"), ("Responder", "enlace"), ("Inicio", "enlace")],
                                     navegador=True, titulo="Correo - Brave"))
        self.n.procesar_texto("haz clic en responder")
        self.assertEqual(self.clics(), [])
        self.assertIn("1, botón Responder; 2, enlace Responder", dichos(self.n)[-1])
        self.n.procesar_texto("haz clic en el 2")
        self.assertEqual(self.clics(), ["Responder"])
        self.assertIs(self.n.acciones.anotado[-1][1], "Responder")

    def test_boton_delicado_pregunta_y_espera_la_tecla(self):
        self.ventanas.append(ventana([("Enviar", "boton"), ("Cancelar", "boton")], navegador=True,
                                     titulo="Gmail - Brave"))
        self.n.procesar_texto("haz clic en enviar")
        self.assertEqual(self.clics(), [])
        self.assertIn("El botón Enviar puede pagar", dichos(self.n)[-1])
        self.n.procesar_escrito("sí")  # escribir sí en la consola NO confirma un botón delicado
        self.assertEqual(self.clics(), [])
        self.assertIn("aprieta Control derecho más Enter", dichos(self.n)[-1])
        self.n.confirmar()  # Control derecho + Enter
        self.assertEqual(self.clics(), ["Enviar"])

    def test_dialogo_que_borra_pregunta_aunque_el_boton_diga_si(self):
        self.ventanas.append(ventana([("Sí", "boton"), ("No", "boton")],
                                     texto="¿Está seguro de que desea eliminar este archivo?"))
        self.n.procesar_texto("sí")
        self.assertEqual(self.clics(), [])
        self.n.cancelar()  # Control derecho + Escape
        self.assertEqual(self.clics(), [])

    def test_si_la_ventana_cambio_no_aprieta(self):
        self.ventanas.append(ventana([("Comprar", "boton")], navegador=True, hwnd=5))
        self.n.procesar_texto("haz clic en comprar")
        self.ventanas.append(ventana([("Comprar", "boton")], navegador=True, hwnd=6))  # otra ventana
        self.n.confirmar()
        self.assertEqual(self.clics(), [])
        self.assertIn("La ventana cambió; no apreté nada.", dichos(self.n))

    def test_si_kuruf_preguntaba_si_es_la_respuesta_a_kuruf(self):
        hecho = []
        self.n._preguntar("¿Hago algo?", lambda: hecho.append(1))
        self.n.procesar_texto("sí")  # dicho con la voz mientras Kuruf preguntaba
        self.assertEqual(self.clics(), [])
        self.assertIsNotNone(self.n.pendiente)  # la pregunta sigue esperando
        self.assertIn("Te estaba preguntando algo", dichos(self.n)[-1])
        self.n.confirmar()
        self.assertEqual(hecho, [1])

    def test_sin_ventana_al_frente(self):
        self.n.acciones.leer_ventana = lambda: None
        self.n.procesar_texto("acepta")
        self.assertIn("No hay ninguna ventana al frente.", dichos(self.n))

    def test_nunca_escribe_contrasenas(self):
        import inspect

        from asistente import acciones_0210

        codigo = inspect.getsource(dialogos) + inspect.getsource(acciones_0210)
        for prohibido in ("SendInput", "keybd_event", "escribir_texto", "SetValue", "ValuePattern"):
            self.assertNotIn(prohibido, codigo)


@unittest.skipUnless(EN_WINDOWS, "solo Windows")
class PruebaDialogoDeVerdad(unittest.TestCase):
    """UI Automation de verdad en una ventana de prueba propia, abierta sin tomar el foco.
    No se aprieta ninguna tecla: el botón se aprieta con UI Automation."""

    def abrir(self, *botones):
        p = subprocess.Popen([PYTHON, str(PROYECTO / "pruebas" / "ventana_botones.py"),
                              "Prueba de diálogos de Kuruf", *botones], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.kill)
        linea = p.stdout.readline().strip()
        self.assertTrue(linea.startswith("LISTA:"), linea)
        return p, int(linea.split(":")[1])

    def leer(self, hwnd):
        return dialogos.Ventana(hwnd, dialogos.titulo(hwnd), "python.exe", False,
                                dialogos.botones_windows(hwnd), " ".join(dialogos.textos_windows(hwnd)))

    def test_lee_los_botones_y_aprieta_no_guardar(self):
        p, hwnd = self.abrir("Guardar", "No guardar", "Cancelar")
        n = nucleo_que_anota()
        n.acciones.simular = False
        n.acciones.leer_ventana = lambda: self.leer(hwnd)
        # Como en Kuruf: las órdenes corren en el hilo del núcleo, que no tiene ventanas wx (si se
        # aprieta desde el hilo con ventanas wx de otras pruebas, Windows les entrega mensajes a medias).
        self.en_hilo(n.procesar_texto, "qué botones hay")
        self.assertIn("1, botón Guardar; 2, botón No guardar; 3, botón Cancelar", dichos(n)[-1])
        self.assertNotIn("Minimizar", dichos(n)[-1])
        self.en_hilo(n.procesar_texto, "no")
        self.assertEqual(p.stdout.readline().strip(), "APRETADO:No guardar")

    @staticmethod
    def en_hilo(funcion, *args):
        hilo = threading.Thread(target=funcion, args=args, name="nucleo-prueba", daemon=True)
        hilo.start()
        hilo.join(20)

    def test_la_ventana_de_atras_si_kuruf_esta_al_frente(self):
        self.assertIsNotNone(dialogos.ventana_objetivo())  # nunca la consola de Kuruf


# ================================================================ 5. ahorro de recursos

class PruebaReconocimientoBajoDemanda(unittest.TestCase):
    def test_listo_sin_cargar_si_el_modelo_esta_instalado(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        self.assertFalse(oido.listo)
        oido.bajo_demanda = True
        self.assertTrue(oido.listo)
        self.assertFalse(oido.cargado)
        oido.ruta_modelo = Path(tempfile.mkdtemp()) / "no-existe"
        self.assertFalse(oido.listo)

    def test_el_nucleo_saluda_sin_cargar_el_modelo(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        from asistente.nucleo import Nucleo
        from test_asistente import SonidosFalsos, VozFalsa

        n = Nucleo(config, VozFalsa(), SonidosFalsos(), oido, Entendedor(), simular=True)
        self.assertTrue(oido.bajo_demanda)
        eventos = []
        n.enviar = lambda tipo, dato=None: eventos.append(tipo)
        with mock.patch.object(threading.Thread, "start"):
            n.iniciar()
        self.assertIn("listo", eventos)
        self.assertFalse(oido.cargado)

    def test_mantener_cargado_y_modo_liviano(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        config.set("rendimiento", "mantener_reconocimiento", True)
        config.set("rendimiento", "liviano", True)
        from asistente.nucleo import Nucleo
        from test_asistente import SonidosFalsos, VozFalsa

        Nucleo(config, VozFalsa(), SonidosFalsos(), oido, Entendedor(), simular=True)
        self.assertFalse(oido.bajo_demanda)
        self.assertEqual(oido.minutos_descarga, 1)

    def test_se_descarga_tras_un_rato_sin_uso(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        oido.bajo_demanda = True
        oido.modelo = object()
        oido.minutos_descarga = 0.001
        oido._programar_descarga()
        time.sleep(0.3)
        self.assertFalse(oido.cargado)

    def test_no_se_descarga_mientras_escucha(self):
        oido = escuchar.Oido(Path(tempfile.mkdtemp()))
        oido.modelo = object()
        oido.escuchando = True
        self.assertFalse(oido.descargar())
        self.assertTrue(oido.cargado)

    def test_si_falla_la_carga_lo_dice(self):
        n = nucleo_que_anota()
        n.oido = mock.Mock(escuchando=True, error_carga="sin modelo")
        n.oido.terminar.return_value = ""
        n._terminar_escucha()
        self.assertTrue(any("modelo" in d.lower() or "voz" in d.lower() for d in dichos(n)))
        self.assertIsNone(n.oido.error_carga)


def _wav_hablado(texto, carpeta):
    """'qué hora es' dicho por una voz de Windows en español, en un .wav de 16 kHz. None si no hay voz."""
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        voz = win32com.client.Dispatch("SAPI.SpVoice")
        elegida = next((v for v in voz.GetVoices() if "spanish" in v.GetDescription().lower()
                        or "español" in v.GetDescription().lower()), None)
        if elegida is None:
            return None
        voz.Voice = elegida
        ruta = Path(carpeta) / "habla.wav"
        archivo = win32com.client.Dispatch("SAPI.SpFileStream")
        formato = win32com.client.Dispatch("SAPI.SpAudioFormat")
        formato.Type = 18  # SAFT16kHz16BitMono
        archivo.Format = formato
        archivo.Open(str(ruta), 3)
        voz.AudioOutputStream = archivo
        voz.Speak(texto)
        archivo.Close()
        return ruta
    except Exception:
        return None


@unittest.skipUnless(EN_WINDOWS and (PROYECTO / "modelos" / "vosk-model-small-es-0.42").is_dir(),
                     "falta el modelo o no es Windows")
class PruebaReconocimientoDeVerdad(unittest.TestCase):
    def test_carga_al_hablar_y_entiende_lo_grabado_mientras_cargaba(self):
        import wave

        ruta = _wav_hablado("qué hora es", tempfile.mkdtemp())
        if ruta is None:
            self.skipTest("no hay una voz de Windows en español")
        oido = escuchar.Oido(PROYECTO / "modelos" / "vosk-model-small-es-0.42")
        oido.bajo_demanda = True
        self.assertFalse(oido.cargado)
        cola = queue.Queue()
        with wave.open(str(ruta), "rb") as w:  # el micrófono ya "grabó" todo antes de cargar el modelo
            while True:
                datos = w.readframes(3200)
                if not datos:
                    break
                cola.put(datos)
        cola.put(None)
        oido._procesar(16000, cola)
        self.assertTrue(oido.cargado)
        self.assertIn("hora", oido._texto)
        self.assertTrue(oido.descargar())
        self.assertFalse(oido.cargado)


class PruebaModoLiviano(unittest.TestCase):
    def test_apaga_los_sonidos_de_trabajo(self):
        from asistente.sonidos import Sonidos

        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        config.set("sonidos", "banco", "identificables")
        s = Sonidos(config, carpeta=Path(tempfile.mkdtemp()))
        self.assertIsNotNone(s.archivo("abrir_ventana"))
        config.set("rendimiento", "liviano", True)
        self.assertIsNone(s.archivo("abrir_ventana"))
        self.assertIsNotNone(s.archivo("error"))  # los avisos importantes siguen

    def test_apaga_el_eco_de_palabras(self):
        from asistente import consola

        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        config.set("consola", "eco_palabras", "siempre")
        self.assertTrue(consola.debe_decir_palabras(config, False, False))
        config.set("rendimiento", "liviano", True)
        self.assertFalse(consola.debe_decir_palabras(config, False, False))

    def test_apaga_las_conexiones(self):
        n = nuevo_nucleo({("rendimiento", "liviano"): True, ("conexiones", "clima_activa"): True,
                          ("conexiones", "clima_ciudad"): "Santiago"})
        n.hay_internet = lambda: True
        n.procesar_texto("cómo está el clima")
        self.assertTrue(any("modo liviano" in d for d in n.voz.dichos), n.voz.dichos)

    def test_revisa_el_tema_con_menos_frecuencia(self):
        from asistente import bandeja

        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        self.assertEqual(bandeja.intervalo_tema(config), bandeja.REVISAR_TEMA_MS)
        config.set("rendimiento", "liviano", True)
        self.assertEqual(bandeja.intervalo_tema(config), bandeja.REVISAR_TEMA_LIVIANO_MS)

    def test_la_agenda_no_se_relee_si_no_cambio(self):
        from asistente.agenda import Agenda

        a = Agenda(Path(tempfile.mkdtemp()) / "agenda.json")
        with mock.patch.object(a, "cargar", wraps=a.cargar) as cargar:
            a.cargar_si_cambio()
            a.cargar_si_cambio()
        cargar.assert_not_called()
        a.archivo.write_text('{"version": 1, "eventos": []}', encoding="utf-8")
        with mock.patch.object(a, "cargar", wraps=a.cargar) as cargar:
            a.cargar_si_cambio()
        cargar.assert_called_once()

    def test_opciones_en_la_ventana_de_configuracion(self):
        from test_version_024 import app_wx

        app_wx()
        from asistente.ventana_config import VentanaConfiguracion

        config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
        v = VentanaConfiguracion(None, config)
        try:
            v.liviano.SetValue(True)
            v.mantener_reconocimiento.SetValue(True)
            v.atenuar.SetValue(False)
            v.guardar_en(config)
            self.assertTrue(config.get("rendimiento", "liviano"))
            self.assertTrue(config.get("rendimiento", "mantener_reconocimiento"))
            self.assertFalse(config.get("sonido", "atenuar"))
        finally:
            v.detener()
            v.Destroy()


# ================================================================ 6. interfaz para Kuruf Agent

class PruebaConector(unittest.TestCase):
    def test_lista_y_entiende_ordenes(self):
        n = nucleo_que_anota()
        claves = {o["clave"] for o in n.conector.ordenes()}
        self.assertIn("hora", claves)
        self.assertEqual(n.conector.entender("qué hora es")["clave"], "hora")
        self.assertIsNone(n.conector.entender("haz mi tarea de matemáticas"))

    def test_ayudante_recibe_lo_que_kuruf_no_entendio(self):
        n = nucleo_que_anota()
        recibido = []
        n.conector.conectar_ayudante(lambda texto: recibido.append(texto) or ["qué hora es", "blablá zumbido"])
        n.procesar_texto("organiza mi escritorio por favor")
        self.assertEqual(recibido, ["organiza mi escritorio por favor"])
        self.assertIn(("texto", "qué hora es"), n.enviados)        # pasa por la cola: mismas reglas
        self.assertNotIn(("texto", "blablá zumbido"), n.enviados)   # lo que Kuruf no conoce, no

    def test_ayudante_no_puede_encadenar_demasiado(self):
        n = nucleo_que_anota()
        n.conector.conectar_ayudante(lambda texto: ["qué hora es"] * 50)
        n.procesar_texto("algo raro que nadie entiende")
        self.assertEqual(n.enviados.count(("texto", "qué hora es")), conector.MAXIMO_PEDIDOS)

    def test_sin_ayudante_todo_sigue_igual(self):
        n = nucleo_que_anota()
        n.procesar_texto("blablá desconocido")
        self.assertTrue(any("blablá" in d for d in n.voz.dichos))

    def test_no_carga_nada_pesado(self):
        import inspect

        codigo = inspect.getsource(conector)
        for pesado in ("import wx", "import vosk", "import numpy", "Thread("):
            self.assertNotIn(pesado, codigo)


if __name__ == "__main__":
    unittest.main()
