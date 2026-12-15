# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de la versión 0.2.11 (version-0.2.11.md): Kuruf en Linux igual que en Windows.

El teclado de Linux se prueba con eventos simulados (sin servidor X): las teclas
pasan por GanchoX11.procesar(), el mismo camino que usan las teclas que llegan por
RECORD. Así se prueban el doble toque, el toque simple y las combinaciones.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading as threading_mod
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import DATOS, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)
from test_version_029 import MICS, MICS_KURUF, SALIDAS, MedidorDePrueba

from asistente import (VERSION, actuar, atenuar, atajos, cambio_rapido, consola, lectura, lugares,  # noqa: E402
                       sistema, teclado, teclado_linux, textos, tutorial, voz)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "empaquetar"))
import construir_deb  # noqa: E402

CONTROL_R, F11, F12, ESPACIO, ENTER, ESCAPE = 0xA3, 0x7A, 0x7B, 0x20, 0x0D, 0x1B
SHIFT_L, Q, M, F9 = 0xA0, 0x51, ord("M"), 0x78
KS = teclado_linux.KEYSYMS


class Teclado:
    """Un GanchoX11 sin servidor X: se le dan teclas como las daría RECORD."""

    def __init__(self, atajos_config=None, nucleo=None):
        self.n = nucleo or nuevo_nucleo()
        self.detector = teclado.Detector(CONTROL_R, 450)
        self.detector.atajos = atajos_config if atajos_config is not None else atajos.mapa(self.n.config)
        self.acciones = []
        self.gancho = teclado_linux.GanchoX11(self.detector, self.acciones.append)
        self.t = 1000

    def tecla(self, nombre, abajo, espera=50):
        """Una tecla por su nombre de X11 ('Control_R', 'F11'), como la entrega RECORD."""
        self.t += espera
        keycode = 200
        vk = teclado_linux.traducir_keysym(KS.get(nombre, 0), keycode)
        self.gancho.procesar(vk, abajo, self.t)

    def toque(self, nombre, espera=50, duracion=80):
        self.tecla(nombre, True, espera)
        self.tecla(nombre, False, duracion)

    def ordenes(self):
        lista = []
        while True:
            try:
                lista.append(self.gancho._ordenes.get_nowait())
            except queue.Empty:
                return lista


# ---------------------------------------------------------------- 1. el error de 0.2.10

class PruebaTraducirTeclas(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 11))

    def test_control_derecho_por_su_numero(self):
        # 0.2.10 usaba XK.keysym_to_string, que para Control_R da None: Kuruf nunca la veía.
        self.assertEqual(teclado_linux.traducir_keysym(0xFFE4, 105), CONTROL_R)
        self.assertEqual(teclado_linux.traducir_keysym(0xFFE3, 37), 0xA2)

    def test_teclas_de_los_atajos(self):
        t = teclado_linux.traducir_keysym
        self.assertEqual(t(0xFFC8, 95), F11)
        self.assertEqual(t(0xFFC9, 96), F12)
        self.assertEqual(t(0xFFC6, 75), F9)
        self.assertEqual(t(0xFF0D, 36), ENTER)
        self.assertEqual(t(0xFF1B, 9), ESCAPE)
        self.assertEqual(t(0x20, 65), ESPACIO)
        self.assertEqual(t(0xFFE5, 66), 0x14)   # Bloq Mayús
        self.assertEqual(t(0xFF63, 118), 0x2D)  # Insert
        self.assertEqual(t(ord("m"), 58), M)
        self.assertEqual(t(ord("q"), 24), Q)
        self.assertEqual(t(0xFFE1, 50), SHIFT_L)
        self.assertEqual(t(0xFF54, 116), 0x28)  # flecha abajo

    def test_otra_tecla(self):
        self.assertEqual(teclado_linux.traducir_keysym(0x3B, 47), teclado_linux.OTRA_TECLA + 47)
        self.assertEqual(teclado_linux.traducir_keysym(0, 47), teclado_linux.OTRA_TECLA + 47)

    def test_cada_atajo_tiene_su_tecla_en_x11(self):
        for nombre, (_, vk) in atajos.TECLAS.items():
            if vk is not None:
                self.assertTrue(teclado_linux.KEYSYMS_DE_VK.get(vk), f"falta la tecla {nombre} en X11")
        self.assertIn(ord("q"), teclado_linux.KEYSYMS_DE_VK[Q])

    def test_mascaras_para_xgrabkey(self):
        m = teclado_linux.mascaras()
        self.assertEqual(len(m), 8)
        self.assertTrue(all(x & teclado_linux.CONTROL_MASK for x in m))
        self.assertIn(teclado_linux.CONTROL_MASK | teclado_linux.MOD2_MASK, m)
        self.assertIn(teclado_linux.CONTROL_MASK | teclado_linux.SHIFT_MASK, m)


# ---------------------------------------------------------------- 2. teclado de Linux con eventos simulados

class PruebaTecladoLinux(unittest.TestCase):
    def setUp(self):
        textos.usar("es")
        self.k = Teclado()

    def test_toque_simple_calla(self):
        self.k.toque("Control_R")
        self.assertEqual(self.k.acciones, ["callar"])

    def test_doble_toque_manteniendo_escucha(self):
        self.k.toque("Control_R")
        self.k.tecla("Control_R", True, 150)
        self.assertEqual(self.k.acciones, ["callar", "empezar"])
        self.k.tecla("Control_R", False, 2000)
        self.assertEqual(self.k.acciones, ["callar", "empezar", "terminar"])

    def test_dos_toques_lentos_no_escuchan(self):
        self.k.toque("Control_R")
        self.k.toque("Control_R", espera=900)
        self.assertEqual(self.k.acciones, ["callar", "callar"])

    def test_mantener_mucho_no_es_toque(self):
        self.k.tecla("Control_R", True)
        self.k.tecla("Control_R", False, 1200)
        self.assertEqual(self.k.acciones, [])

    def test_combinaciones(self):
        casos = [("F11", "atajo_titulo"), ("F12", "atajo_consola"), ("r", "atajo_recomendaciones"),
                 ("t", "atajo_tutorial"), ("u", "atajo_ultimo"), ("m", "atajo_microfono"),
                 ("F9", "atajo_salida"), ("Escape", "atajo_cerrar")]
        for tecla, accion in casos:
            with self.subTest(tecla=tecla):
                self.k.acciones.clear()
                self.k.tecla("Control_R", True, 1000)
                self.k.toque(tecla)
                self.k.tecla("Control_R", False)
                self.assertEqual(self.k.acciones, [accion])

    def test_configuracion_con_la_tecla_que_no_usa_orca(self):
        tecla = atajos.tecla_de(self.k.n.config, "configuracion")
        nombre = {"insert": "Insert", "bloq_mayus": "Caps_Lock"}[tecla]
        self.k.tecla("Control_R", True, 1000)
        self.k.toque(nombre)
        self.k.tecla("Control_R", False)
        self.assertEqual(self.k.acciones, ["atajo_configuracion"])

    def test_shift_cambia_al_anterior_y_shift_q_cierra(self):
        self.k.tecla("Control_R", True, 1000)
        self.k.tecla("Shift_L", True)
        self.k.toque("m")
        self.k.toque("F9")
        self.k.toque("q")
        self.k.tecla("Shift_L", False)
        self.k.tecla("Control_R", False)
        self.assertEqual(self.k.acciones, ["atajo_microfono_anterior", "atajo_salida_anterior", "cerrar"])

    def test_enter_y_escape_cuando_pregunta(self):
        self.k.detector.esperando_confirmacion = True
        self.k.tecla("Control_R", True, 1000)
        self.k.toque("Return")
        self.k.tecla("Control_R", False)
        self.k.tecla("Control_R", True, 1000)
        self.k.toque("Escape")
        self.k.tecla("Control_R", False)
        self.assertEqual(self.k.acciones, ["confirmar", "cancelar"])

    def test_dictar_con_la_barra(self):
        self.k.tecla("Control_R", True, 1000)
        self.k.tecla("space", True)
        self.k.tecla("space", True, 30)  # repetición automática
        self.assertEqual(self.k.acciones, ["dictar_empezar"])
        self.k.tecla("space", False, 3000)
        self.k.tecla("Control_R", False)
        self.assertEqual(self.k.acciones, ["dictar_empezar", "dictar_terminar"])

    def test_control_izquierdo_no_hace_nada(self):
        self.k.toque("Control_L")
        self.k.tecla("Control_L", True, 1000)
        self.k.toque("F11")
        self.k.tecla("Control_L", False)
        self.assertEqual(self.k.acciones, [])

    def test_una_tecla_entre_toques_corta_el_doble(self):
        self.k.toque("Control_R")
        self.k.toque("a")
        self.k.tecla("Control_R", True, 100)
        self.k.tecla("Control_R", False, 2000)
        self.assertNotIn("empezar", self.k.acciones)


class PruebaTomarTeclas(unittest.TestCase):
    """XGrabKey: mientras Control derecho está apretado se toman las teclas de los atajos."""

    def setUp(self):
        self.k = Teclado()

    def test_toma_al_apretar_y_suelta_al_soltar(self):
        self.k.tecla("Control_R", True)
        self.k.tecla("Control_R", True, 30)  # repetición: no pide tomar otra vez
        self.k.tecla("Control_R", False)
        ordenes = self.k.ordenes()
        self.assertEqual([o for o, _ in ordenes], ["tomar", "soltar"])
        tomadas = ordenes[0][1]
        for vk in (F11, F12, ESPACIO, Q, M, F9, ESCAPE):
            self.assertIn(vk, tomadas)
        self.assertNotIn(ENTER, tomadas)  # Enter solo cuando Kuruf pregunta, como en Windows

    def test_enter_se_toma_cuando_pregunta(self):
        self.k.detector.esperando_confirmacion = True
        self.assertIn(ENTER, teclado_linux.teclas_a_tomar(self.k.detector))

    def test_control_izquierdo_no_toma_nada(self):
        self.k.toque("Control_L")
        self.assertEqual(self.k.ordenes(), [])

    def test_sabe_si_la_tecla_esta_apretada(self):
        self.k.tecla("Control_R", True)
        self.assertTrue(teclado_linux.apretada(CONTROL_R))
        self.k.tecla("Control_R", False)
        self.assertFalse(teclado_linux.apretada(CONTROL_R))

    def test_un_error_no_corta_el_teclado(self):
        k = Teclado()
        k.gancho.al_accion = mock.Mock(side_effect=RuntimeError("falla"))
        k.toque("Control_R")  # no debe lanzar
        k.gancho.al_accion = k.acciones.append
        k.toque("Control_R", espera=900)
        self.assertEqual(k.acciones, ["callar"])

    def test_tomar_con_un_servidor_falso(self):
        class Error:
            BadAccess = object()

            class CatchError:
                def __init__(self, *_):
                    pass

                def get_error(self):
                    return None
        d, raiz = mock.Mock(), mock.Mock()
        d.keysym_to_keycode.side_effect = lambda ks: 95 if ks == KS["F11"] else (24 if ks in (0x51, 0x71) else 0)
        tomadas = self.k.gancho._tomar(d, raiz, [F11, Q], mock.Mock(GrabModeAsync=1), Error)
        self.assertEqual(len(tomadas), 16)  # 2 teclas x 8 combinaciones (Q y q son la misma tecla)
        self.assertEqual({k for k, _ in tomadas}, {95, 24})


class PruebaConsolaLinux(unittest.TestCase):
    def test_tecla_del_asistente_en_linux(self):
        n = nuevo_nucleo()
        with mock.patch.object(consola.sys, "platform", "linux"):
            teclado_linux._apretadas.add(CONTROL_R)
            try:
                self.assertTrue(consola.tecla_asistente_apretada(n.config))
            finally:
                teclado_linux._apretadas.discard(CONTROL_R)
            self.assertFalse(consola.tecla_asistente_apretada(n.config))

    def test_orca_dice_palabras(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "user-settings.conf"
            f.write_text(json.dumps({"general": {"enableEchoByWord": False},
                                     "profiles": {"default": {"enableEchoByWord": True}}}), encoding="utf-8")
            self.assertTrue(consola.orca_dice_palabras(f))
            f.write_text(json.dumps({"general": {}}), encoding="utf-8")
            self.assertFalse(consola.orca_dice_palabras(f))
            self.assertFalse(consola.orca_dice_palabras(Path(d) / "no-existe"))


# ---------------------------------------------------------------- 3. voz como Orca

class PruebaVozLinux(unittest.TestCase):
    def test_velocidad_de_voz_conf_de_poto(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "voz.conf"
            f.write_text("# voz.conf\nORCA_RATE=57\nSPD_RATE=16\nSPD_PITCH=0\nSPD_MODULO=piper\nMETODO=prioridad\n",
                         encoding="utf-8")
            self.assertEqual(voz.velocidad_como_orca(f, Path(d) / "nada"), (16, 0, "piper", ""))

    def test_velocidad_calculada_de_orca(self):
        with tempfile.TemporaryDirectory() as d:
            o = Path(d) / "user-settings.conf"
            o.write_text(json.dumps({"general": {"voices": {"default": {"rate": 54, "average-pitch": 4.5}}}}),
                         encoding="utf-8")
            self.assertEqual(voz.velocidad_como_orca(Path(d) / "nada", o), (10, 0, "piper", ""))
            self.assertEqual(voz.velocidad_como_orca(Path(d) / "nada", Path(d) / "nada"), (0, 0, "piper", ""))

    def test_orden_de_spd_say(self):
        textos.usar("es")
        m = voz.MotorSpeechd()
        m._modulos = {"piper", "espeak-ng"}
        with mock.patch.object(voz, "velocidad_como_orca", return_value=(16, 0, "piper", "")):
            orden = m.orden("Hola")
        self.assertEqual(orden[:2], ["spd-say", "-w"])
        self.assertIn("important", orden)  # Orca no la interrumpe
        self.assertEqual(orden[orden.index("-o") + 1], "piper")
        self.assertEqual(orden[orden.index("-r") + 1], "16")
        self.assertEqual(orden[-2:], ["--", "Hola"])
        m._modulos = {"espeak-ng"}
        with mock.patch.object(voz, "velocidad_como_orca", return_value=(16, 0, "piper", "")):
            self.assertNotIn("-o", m.orden("Hola"))  # sin piper, la voz de siempre
        m.ajustar("", 3)
        with mock.patch.object(voz, "velocidad_como_orca", return_value=(16, 0, "piper", "")):
            orden = m.orden("Hola")
        self.assertEqual(orden[orden.index("-r") + 1], "30")  # la velocidad elegida en Kuruf manda


# ---------------------------------------------------------------- 4. textos de Linux

class PruebaTextosLinux(unittest.TestCase):
    def tearDown(self):
        textos.usar("es")

    def test_en_linux_dice_orca(self):
        textos.usar("es")
        with mock.patch.object(textos, "EN_LINUX", True):
            self.assertIn("Orca", textos.t("desc.voz"))
            self.assertNotIn("Windows", textos.t("nucleo.mic_predeterminado"))
            self.assertNotIn("NVDA", textos.t("tutorial.paso_dispositivos", microfono="M", salida="F9"))
        with mock.patch.object(textos, "EN_LINUX", False):
            self.assertIn("NVDA", textos.t("desc.voz"))

    def test_en_ingles_tambien(self):
        textos.usar("en")
        with mock.patch.object(textos, "EN_LINUX", True):
            self.assertIn("Orca", textos.t("desc.voz"))
            self.assertEqual(textos.t("linux.no_disponible"), "This is not on Linux yet.")

    def test_tutorial_con_las_teclas_de_orca(self):
        textos.usar("es")
        n = nuevo_nucleo()
        with mock.patch.object(tutorial.sys if hasattr(tutorial, "sys") else sys, "platform", "linux"), \
                mock.patch("asistente.lectores.lector_activo", return_value=True), \
                mock.patch.object(atajos, "teclas_nvda", return_value={"bloq_mayus"}), \
                mock.patch.object(textos, "EN_LINUX", True):
            texto = tutorial.texto_completo(n.config)
        self.assertIn("teclas de Orca", texto)
        self.assertIn("Bloq Mayús más I", texto)
        self.assertNotIn("NVDA", texto)

    def test_todas_las_claves_de_linux_existen_en_ingles(self):
        es = {k for k in textos._tabla("es") if k.endswith(".linux") or k.startswith(("ayuda.releer_orca", "linux."))}
        en = set(textos._tabla("en"))
        self.assertTrue(es)
        self.assertEqual(sorted(es - en), [])


# ---------------------------------------------------------------- 5. lugares, sistema y acciones

class PruebaLugaresMate(unittest.TestCase):
    def test_reconoce_mate(self):
        with mock.patch.object(lugares, "EN_WINDOWS", False), \
                mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "MATE", "DESKTOP_SESSION": "mate"}):
            self.assertEqual(lugares.escritorio(), "mate")

    def test_que_abre_en_mate(self):
        tabla = lugares.cargar()
        esperado = {"panel_control": "mate-control-center", "explorador": "caja", "papelera": "caja trash:///",
                    "sonido": "mate-volume-control | pavucontrol", "documentos": "carpeta:Documents"}
        for clave, texto in esperado.items():
            lugar = next(l for l in tabla if l.clave == clave)
            self.assertEqual(lugares.accion_para(lugar, "mate"), texto)
        sin_mate = [l.clave for l in tabla if "mate" not in l.acciones]
        self.assertEqual(sin_mate, [])


class PruebaSistemaLinux(unittest.TestCase):
    def test_comandos_en_ingles_tecnico(self):
        llamadas = []

        def correr(comando, **opciones):
            llamadas.append(opciones)
            return mock.Mock(returncode=0, stdout=b"Name: x\n")
        with mock.patch.object(sistema, "EN_WINDOWS", False), mock.patch.object(sistema.subprocess, "run", correr):
            sistema._correr(["pactl", "list", "sinks"])
        self.assertEqual(llamadas[0]["env"]["LC_ALL"], "C.UTF-8")

    def test_no_baja_la_voz_de_orca(self):
        for nombre in ("sd_piper", "piper", "sd_espeak-ng", "speech-dispatcher", "orca"):
            self.assertTrue(atenuar.no_bajar(nombre, 1234, propio=1))
        self.assertFalse(atenuar.no_bajar("firefox-esr", 1234, propio=1))


class PruebaAccionesLinux(unittest.TestCase):
    def test_reconoce_lo_que_es_de_windows(self):
        self.assertTrue(actuar.es_de_windows(AttributeError("module 'ctypes' has no attribute 'windll'")))
        self.assertTrue(actuar.es_de_windows(ModuleNotFoundError("No module named 'winreg'", name="winreg")))
        self.assertFalse(actuar.es_de_windows(AttributeError("'NoneType' object has no attribute 'x'")))

    def test_aviso_hablado_en_linux(self):
        textos.usar("es")
        n = nuevo_nucleo()
        intencion = mock.Mock()
        intencion.orden.accion = "bateria"
        with mock.patch.object(actuar.sys, "platform", "linux"), \
                mock.patch.object(actuar.Acciones, "accion_bateria",
                                  side_effect=AttributeError("module 'ctypes' has no attribute 'windll'")):
            r = n.acciones.ejecutar(intencion)
        self.assertEqual(r.respuesta, "Esto todavía no está en Linux.")

    def test_bateria_linux(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(actuar.bateria_linux(d))
            b = Path(d) / "BAT0"
            b.mkdir()
            (b / "capacity").write_text("87\n")
            (b / "status").write_text("Charging\n")
            self.assertEqual(actuar.bateria_linux(d), (87, "Charging"))


class PruebaProgramaLinux(unittest.TestCase):
    def test_nombre_del_menu(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "xfce4-terminal.desktop").write_text(
                "[Desktop Entry]\nName=Xfce Terminal\nName[es]=Terminal de Xfce\nExec=xfce4-terminal\n"
                "StartupWMClass=Xfce4-terminal\n", encoding="utf-8")
            (Path(d) / "oculto.desktop").write_text("[Desktop Entry]\nName=Oculto\nNoDisplay=true\n",
                                                    encoding="utf-8")
            with mock.patch.dict(os.environ, {"LANG": "es_CL.UTF-8"}):
                tabla = lectura._leer_aplicaciones([d])
        self.assertEqual(lectura.nombre_aplicacion_linux("xfce4-terminal", None, tabla), "Terminal de Xfce")
        self.assertEqual(lectura.nombre_aplicacion_linux("otro", "Xfce4-terminal", tabla), "Terminal de Xfce")
        self.assertIsNone(lectura.nombre_aplicacion_linux("oculto", None, tabla))


class PruebaMicrofonoLinux(unittest.TestCase):
    """Control derecho + M en Linux: Kuruf sigue al micrófono predeterminado del sistema."""

    def setUp(self):
        textos.usar("es")
        self.n = nuevo_nucleo({("microfono", "nombre"): ""})
        self.n.enviados = []
        self.n.enviar = lambda tipo, dato=None: self.n.enviados.append((tipo, dato))
        self.defecto = [MICS[0]]
        MedidorDePrueba.falla, MedidorDePrueba.mudos = set(), set()
        parches = [
            mock.patch.object(sistema, "dispositivos",
                              side_effect=lambda flujo: list(MICS if flujo == sistema.ENTRADA else SALIDAS)),
            mock.patch.object(sistema, "predeterminado", side_effect=lambda flujo: self.defecto[0]),
            mock.patch.object(sistema, "cambiar_predeterminado",
                              side_effect=lambda ident: self.defecto.__setitem__(
                                  0, next(m for m in MICS if m[0] == ident))),
            mock.patch("asistente.escuchar.listar_microfonos", return_value=["pipewire", "default"]),
            mock.patch("asistente.microfono.Medidor", MedidorDePrueba),
            mock.patch.object(cambio_rapido, "SEGUNDOS_MEDIR", 0.01),
            mock.patch.object(threading_mod.Thread, "start", lambda hilo: hilo.run()),
            mock.patch.object(cambio_rapido.sys, "platform", "linux"),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)

    def test_cambia_el_del_sistema_y_kuruf_lo_sigue(self):
        self.assertEqual(self.n.cambio_rapido().microfono(1), 2)
        self.assertEqual(self.defecto[0][0], "{m2}")
        self.assertEqual(self.n.config.get("microfono", "nombre"), "")
        dichos = [d for t, d in self.n.enviados if t == "decir"] + [getattr(self.n, "ultimo_dicho", "")]
        self.assertFalse(any("no funciona" in (d or "") for d in dichos))


# ---------------------------------------------------------------- 6. paquete e instalador de doble clic

class PruebaInstaladorKuruf(unittest.TestCase):
    def test_pide_la_contrasena_una_vez_y_no_borra_datos(self):
        sh = construir_deb.INSTALAR_KURUF_SH
        self.assertEqual(sh.count("sudo -v"), 1)
        self.assertNotIn("pkexec", sh)
        for peligro in ("rm -rf \"$DATOS", "rm -r \"$DATOS", "rm -rf ~/.config/kuruf", "rm -rf $HOME/.config/kuruf",
                        "purge"):
            self.assertNotIn(peligro, sh)
        self.assertIn('cp -a "$DATOS" "$RESP"', sh)
        self.assertIn("Toca dos veces Control derecho y mantenlo. Di: hola.", sh)
        self.assertIn(".config/autostart/kuruf.desktop", sh)
        self.assertIn("X-MATE-Autostart-enabled=true", sh)
        for dep in ("python3-xlib", "wmctrl", "xdotool"):
            self.assertIn(dep, sh)
        self.assertIn("| sort -V | tail -n 1)", sh)

    def test_desinstalar_no_borra_datos(self):
        self.assertNotIn(".config", construir_deb.PRERM)
        self.assertNotIn("$HOME", construir_deb.PRERM)
        self.assertFalse(hasattr(construir_deb, "POSTRM"))

    def test_lanzador_con_el_truco_de_poto(self):
        d = construir_deb.INSTALAR_KURUF_DESKTOP.format(v="0.2.11")
        self.assertIn("""Exec=sh -c 'exec bash "$(dirname "$1")/instalar-kuruf.sh"' instalar %k""", d)
        self.assertIn("Terminal=true", d)

    def test_carpeta_del_pendrive(self):
        with tempfile.TemporaryDirectory() as d:
            salida = Path(d)
            deb = salida / "kuruf_0.2.11-1_amd64.deb"
            deb.write_bytes(b"!<arch>\n")
            with mock.patch.object(construir_deb, "version", return_value="0.2.11"):
                carpeta = construir_deb.armar_pendrive_kuruf(deb, salida)
            nombres = sorted(p.name for p in carpeta.iterdir())
            self.assertEqual(nombres, sorted(["kuruf_0.2.11_amd64.deb", "instalar-kuruf.sh",
                                              "instalar-kuruf.desktop", "LEEME-Kuruf-Linux.txt"]))
            for n in ("instalar-kuruf.sh", "instalar-kuruf.desktop", "LEEME-Kuruf-Linux.txt"):
                datos = (carpeta / n).read_bytes()
                self.assertNotIn(b"\r\n", datos)
                self.assertFalse(datos.startswith(b"\xef\xbb\xbf"))
            bash = shutil.which("bash") or r"C:\Program Files\Git\bin\bash.exe"
            if Path(bash).exists():
                r = subprocess.run([bash, "-n", str(carpeta / "instalar-kuruf.sh")], capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
