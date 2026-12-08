# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de la versión 0.2.8 (version-0.2.8.md).

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import logging
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import DATOS, VozFalsa, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

import wx  # noqa: E402

from asistente import microfono, proteccion  # noqa: E402
from asistente.configuracion import Configuracion  # noqa: E402

_app = wx.App.Get() or wx.App()


def esperar_wx(segundos):
    """Deja correr los eventos de wx un rato (para los CallLater pendientes)."""
    bucle = wx.GUIEventLoop()
    wx.CallLater(int(segundos * 1000), bucle.Exit)
    bucle.Run()


class MedidorFalso:
    abiertos = []
    falla = set()

    def __init__(self, nombre=""):
        self.nombre = nombre
        self.nivel = self.maximo = 0.0
        self.cerrado = False

    def abrir(self):
        if self.nombre in MedidorFalso.falla:
            return False
        MedidorFalso.abiertos.append(self)
        return True

    def reiniciar_maximo(self):
        self.maximo = 0.0

    def cerrar(self):
        self.cerrado = True


def config_nueva():
    return Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")


# ---------------------------------------------------------------- 0.1 micrófono

class PruebaCambiarMicrofono(unittest.TestCase):
    def setUp(self):
        MedidorFalso.abiertos = []
        MedidorFalso.falla = set()
        parche = mock.patch.object(microfono, "Medidor", MedidorFalso)
        parche.start()
        self.addCleanup(parche.stop)
        listar = mock.patch("asistente.ventana_config.listar_microfonos",
                            return_value=["Mic A", "Mic B"])
        listar.start()
        self.addCleanup(listar.stop)

    def ventana(self, config=None):
        from asistente.ventana_config import VentanaConfiguracion

        self.voz = VozFalsa()
        return VentanaConfiguracion(None, config or config_nueva(), voz=self.voz)

    def test_prueba_pendiente_no_corre_despues_de_cerrar(self):
        """El error de la 0.2.7: la prueba del micrófono quedaba pendiente y corría con la
        ventana ya destruida, y Windows cerraba Kuruf."""
        v = self.ventana()
        v.empezar_medidores()
        v.mics["Mic B"].SetValue(True)
        v._prueba_hablada()
        self.assertTrue(v._pendientes)
        v.Destroy()
        self.assertTrue(v._detenida)
        self.assertFalse(v._pendientes)
        self.assertTrue(all(m.cerrado for m in MedidorFalso.abiertos))
        dichos = len(self.voz.dichos)
        esperar_wx(2.2)  # pasa la hora en que habría corrido la prueba
        self.assertEqual(len(self.voz.dichos), dichos)

    def test_cambio_rapido_cancela_la_prueba_anterior(self):
        v = self.ventana()
        try:
            v.empezar_medidores()
            v._prueba_hablada()
            primeras = set(v._pruebas)
            v._prueba_hablada()
            self.assertTrue(primeras.isdisjoint(v._pruebas))
            self.assertTrue(all(not c.IsRunning() for c in primeras))
        finally:
            v.Destroy()

    def test_error_en_algo_pendiente_no_se_escapa(self):
        v = self.ventana()
        try:
            with self.assertLogs("asistente.ventana_config", logging.ERROR):
                v._llamar_luego(10, lambda: 1 / 0)
                esperar_wx(0.3)
        finally:
            v.Destroy()

    def test_detener_dos_veces_no_falla(self):
        v = self.ventana()
        v.detener()
        v.detener()
        v.Destroy()

    def _app_falsa(self, config):
        from asistente.bandeja import AppAsistente

        app = AppAsistente.__new__(AppAsistente)
        app.nucleo = nuevo_nucleo()
        app.nucleo.config = config
        return app

    def test_microfono_que_falla_vuelve_al_anterior(self):
        config = config_nueva()
        config.set("microfono", "nombre", "Mic B")
        app = self._app_falsa(config)
        with mock.patch.object(microfono, "se_puede_abrir", return_value=False):
            self.assertFalse(app.revisar_microfono("Mic A"))
        self.assertEqual(config.get("microfono", "nombre"), "Mic A")

    def test_microfono_que_funciona_queda(self):
        config = config_nueva()
        config.set("microfono", "nombre", "Mic B")
        app = self._app_falsa(config)
        with mock.patch.object(microfono, "se_puede_abrir", return_value=True):
            self.assertTrue(app.revisar_microfono("Mic A"))
        self.assertEqual(config.get("microfono", "nombre"), "Mic B")

    def test_se_puede_abrir_cierra_siempre(self):
        MedidorFalso.falla = {"Roto"}
        self.assertFalse(microfono.se_puede_abrir("Roto"))
        self.assertTrue(microfono.se_puede_abrir("Mic A"))
        self.assertTrue(MedidorFalso.abiertos[-1].cerrado)

    def test_hay_texto_para_avisar(self):
        from asistente import textos

        for idioma in ("es", "en"):
            textos.usar(idioma)
            self.assertTrue(textos.t("config.mic_fallo"))
            self.assertTrue(textos.t("nucleo.error_seguir"))
        textos.usar("es")
        self.assertEqual(textos.t("config.mic_fallo"), "No pude usar ese micrófono; sigo con el anterior.")


class OidoQueFalla:
    listo = True
    escuchando = False

    def __init__(self, fallan):
        self.fallan = fallan
        self.abiertos = []

    def empezar(self, nombre=""):
        if nombre in self.fallan:
            raise OSError("PortAudio: dispositivo no disponible")
        self.abiertos.append(nombre)
        self.escuchando = True


class PruebaMicrofonoAlEscuchar(unittest.TestCase):
    def test_si_el_elegido_falla_usa_el_predeterminado(self):
        n = nuevo_nucleo({("microfono", "nombre"): "Mic roto"})
        n.oido = OidoQueFalla({"Mic roto"})
        n._empezar_escucha()
        self.assertEqual(n.oido.abiertos, [""])
        self.assertIn("empezar", n.sonidos.tocados)
        self.assertTrue(any("predeterminado" in d for d in n.voz.dichos))

    def test_si_fallan_todos_lo_dice_y_sigue(self):
        n = nuevo_nucleo({("microfono", "nombre"): "Mic roto"})
        n.oido = OidoQueFalla({"Mic roto", ""})
        n._empezar_escucha()
        self.assertIn("error", n.sonidos.tocados)
        self.assertIn("No pude usar el micrófono.", n.voz.dichos)


class PruebaProteccion(unittest.TestCase):
    def setUp(self):
        self.gancho, self.gancho_hilo = sys.excepthook, threading.excepthook
        self.addCleanup(setattr, sys, "excepthook", self.gancho)
        self.addCleanup(setattr, threading, "excepthook", self.gancho_hilo)
        proteccion._ultimo_aviso = 0.0

    def test_error_sin_capturar_se_anota_y_avisa(self):
        avisos = []
        proteccion.instalar(avisar=lambda: avisos.append(1))
        try:
            raise ValueError("prueba")
        except ValueError:
            with self.assertLogs("asistente.proteccion", logging.ERROR):
                sys.excepthook(*sys.exc_info())
        self.assertEqual(avisos, [1])

    def test_error_en_un_hilo_no_cierra(self):
        avisos = []
        proteccion.instalar(avisar=lambda: avisos.append(1))
        with self.assertLogs("asistente.proteccion", logging.ERROR):
            h = threading.Thread(target=lambda: 1 / 0)
            h.start()
            h.join()
        self.assertEqual(avisos, [1])

    def test_no_repite_el_aviso_seguido(self):
        avisos = []
        proteccion.instalar(avisar=lambda: avisos.append(1))
        with self.assertLogs("asistente.proteccion", logging.ERROR):
            for _ in range(3):
                proteccion.protegido(lambda: 1 / 0)
        self.assertEqual(avisos, [1])


# ---------------------------------------------------------------- 0.2 sin anclar

class PruebaSinAnclar(unittest.TestCase):
    def test_no_se_sugiere_anclar_a_la_barra_de_tareas(self):
        from asistente.configuracion import PROYECTO

        archivos = [PROYECTO / "empaquetar" / "instalador.iss", PROYECTO / "LEEME.md",
                    PROYECTO / "textos_es.ini", PROYECTO / "textos_en.ini",
                    PROYECTO / "instalador-y-primer-inicio.md"]
        for archivo in archivos:
            texto = archivo.read_text(encoding="utf-8-sig")
            self.assertNotIn("Anclar a la barra", texto, archivo.name)
            self.assertNotIn("Pin to taskbar", texto, archivo.name)
            self.assertNotIn("TextoAnclar", texto, archivo.name)

    def test_quedan_las_casillas_de_escritorio_y_menu_inicio(self):
        from asistente.configuracion import PROYECTO

        iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")
        self.assertIn('Name: "escritorio"', iss)
        self.assertIn('Name: "menuinicio"', iss)


if __name__ == "__main__":
    unittest.main()
