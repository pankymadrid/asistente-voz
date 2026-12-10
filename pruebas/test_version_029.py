# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de la versión 0.2.9 (version-0.2.9.md): consola, foco de las ventanas,
gancho del teclado, certificados, instalador y cambio rápido de micrófono.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import ssl
import threading as threading_mod
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import DATOS, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

import wx  # noqa: E402

from asistente import bandeja, foco, proteccion, red, teclado  # noqa: E402
from asistente.configuracion import PROYECTO  # noqa: E402
from asistente.consola import Consola  # noqa: E402

_app = wx.App.Get() or wx.App()


def esperar_wx(segundos):
    """Deja correr los eventos de wx un rato."""
    bucle = wx.GUIEventLoop()
    wx.CallLater(int(segundos * 1000), bucle.Exit)
    bucle.Run()


def nucleo_que_anota():
    n = nuevo_nucleo()
    n.enviados = []
    n.enviar = lambda tipo, dato=None: n.enviados.append((tipo, dato))
    return n


def tecla(codigo, control=False):
    evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    evento.SetKeyCode(codigo)
    evento.SetControlDown(control)
    return evento


# ---------------------------------------------------------------- 1. consola

class PruebaConsolaEnter(unittest.TestCase):
    """Escribir en la casilla de la consola y apretar Enter envía la orden."""

    def setUp(self):
        self.n = nucleo_que_anota()
        self.n.config.set("consola", "mantener_abierta", True)
        self.c = Consola(None, self.n)

    def tearDown(self):
        if self.c:
            self.c.Destroy()
        esperar_wx(0.05)

    def _con_foco_en(self, control):
        return mock.patch.object(wx.Window, "FindFocus", staticmethod(lambda: control))

    def test_enter_envia_la_orden_escrita(self):
        self.c.orden.ChangeValue("dime la hora")
        with self._con_foco_en(self.c.orden):
            self.c._tecla(tecla(wx.WXK_RETURN))
        self.assertIn(("escrito", "dime la hora"), self.n.enviados)
        self.assertEqual(self.c.orden.GetValue(), "")

    def test_control_enter_y_enter_del_teclado_numerico(self):
        for codigo, control in ((wx.WXK_RETURN, True), (wx.WXK_NUMPAD_ENTER, False)):
            self.c.orden.ChangeValue("qué día es")
            with self._con_foco_en(self.c.orden):
                self.c._tecla(tecla(codigo, control))
        self.assertEqual(self.n.enviados.count(("escrito", "qué día es")), 2)

    def test_enter_desde_mantener_abierta_tambien_envia(self):
        self.c.orden.ChangeValue("abre brave")
        with self._con_foco_en(self.c.mantener):
            self.c._tecla(tecla(wx.WXK_RETURN))
        self.assertIn(("escrito", "abre brave"), self.n.enviados)

    def test_enter_en_el_boton_cerrar_no_envia(self):
        self.c.orden.ChangeValue("abre brave")
        evento = tecla(wx.WXK_RETURN)
        with self._con_foco_en(self.c.boton_cerrar):
            self.c._tecla(evento)
        self.assertEqual(self.n.enviados, [])

    def test_orden_traida_del_historial_se_envia_con_enter(self):
        self.c.historial.agregar("dime la hora")
        with self._con_foco_en(self.c.orden):
            self.c._tecla(tecla(wx.WXK_UP))
            self.assertEqual(self.c.orden.GetValue(), "dime la hora")
            self.c._tecla(tecla(wx.WXK_RETURN))
        self.assertIn(("escrito", "dime la hora"), self.n.enviados)

    def test_se_cierra_sola_si_no_esta_marcada_mantener(self):
        self.c.mantener.SetValue(False)
        self.c.orden.ChangeValue("dime la hora")
        with self._con_foco_en(self.c.orden):
            self.c._tecla(tecla(wx.WXK_RETURN))
        esperar_wx(0.2)
        self.assertFalse(self.c)  # se destruyó
        self.c = None


@unittest.skipUnless(sys.platform == "win32", "solo Windows")
class PruebaConsolaVentanaReal(unittest.TestCase):
    """Teclas de verdad (SendInput) en la ventana de la consola, al frente."""

    def setUp(self):
        self.n = nucleo_que_anota()
        self.n.config.set("consola", "mantener_abierta", True)
        self.n.config.set("consola", "autocorrector", False)
        self.c = Consola(None, self.n)
        self.c.Show()
        bandeja.traer_al_frente(self.c, self.c.orden)
        esperar_wx(0.4)
        if not foco.esta_al_frente(self.c.GetHandle()):
            self.c.Destroy()
            self.skipTest("Windows no dejó la consola al frente (alguien está usando el teclado)")

    def tearDown(self):
        if self.c:
            self.c.Destroy()
        esperar_wx(0.05)

    def _foco_en_la_consola(self):
        """0.2.10: se revisa ANTES DE CADA TECLA que la consola de prueba siga al frente y con
        el foco en su casilla (en la 0.2.9 una prueba pudo escribir en otra ventana)."""
        return foco.esta_al_frente(self.c.GetHandle()) and wx.Window.FindFocus() is self.c.orden

    def _tecla(self, codigo, modificador=wx.MOD_NONE):
        esperar_wx(0.03)
        if not self._foco_en_la_consola():
            self.skipTest("la consola de prueba perdió el foco: no aprieto ninguna tecla más")
        wx.UIActionSimulator().Char(codigo, modificador)

    def _escribir(self, texto):
        """Escribe con teclas de verdad, letra por letra, solo mientras la consola de prueba
        sigue al frente con el foco en la casilla; si las teclas no llegaron a la casilla, no
        aprieta Enter (así nunca se escribe ni se aprieta Enter en otra ventana)."""
        self.c.orden.SetFocus()
        esperar_wx(0.1)
        for letra in texto:
            self._tecla(ord(letra))
        esperar_wx(0.3)
        if self.c.orden.GetValue() != texto:
            self.skipTest(f"las teclas no llegaron a la consola ({self.c.orden.GetValue()!r})")

    def test_escribir_y_apretar_enter(self):
        self._escribir("dime la hora")
        self._tecla(wx.WXK_RETURN)
        esperar_wx(0.4)
        self.assertIn(("escrito", "dime la hora"), self.n.enviados)

    def test_escribir_y_apretar_control_enter(self):
        self._escribir("que dia es")
        self._tecla(wx.WXK_RETURN, wx.MOD_CONTROL)
        esperar_wx(0.4)
        self.assertIn(("escrito", "que dia es"), self.n.enviados)


class PruebaFallasNoCierranKuruf(unittest.TestCase):
    def test_en_windows_faulthandler_no_recorre_otros_hilos(self):
        # Recorrer los otros hilos ante un aviso de COM cerraba Kuruf al abrir la consola.
        self.assertEqual(proteccion.TODOS_LOS_HILOS, sys.platform != "win32")

    def test_faulthandler_se_activa_con_ese_valor(self):
        with mock.patch.object(proteccion, "_archivo_fallas", None), \
                mock.patch("faulthandler.enable") as activar:
            proteccion.instalar(Path(DATOS))
        self.assertEqual(activar.call_args.kwargs["all_threads"], proteccion.TODOS_LOS_HILOS)


# ---------------------------------------------------------------- 2. foco y gancho

@unittest.skipUnless(sys.platform == "win32", "solo Windows")
class PruebaFoco(unittest.TestCase):
    def test_trae_al_frente_un_dialogo(self):
        d = wx.Dialog(None, title="Prueba de foco de Kuruf")
        try:
            d.Show()
            bandeja.traer_al_frente(d)
            esperar_wx(0.3)
            if not foco.esta_al_frente(d.GetHandle()):
                self.skipTest("Windows no lo permitió en este momento")
            self.assertTrue(foco.esta_al_frente(d.GetHandle()))
        finally:
            d.Destroy()

    def test_ventana_cerrada_no_falla(self):
        d = wx.Dialog(None, title="x")
        d.Destroy()
        esperar_wx(0.05)
        bandeja.traer_al_frente(d)  # no debe lanzar error
        self.assertIsNone(foco.forzar_primer_plano(0))

    def test_permitir_primer_plano_no_falla(self):
        foco.permitir_primer_plano()


class PruebaGancho(unittest.TestCase):
    def test_reinstala_el_gancho_cada_minuto(self):
        self.assertEqual(teclado.REINSTALAR_GANCHO_MS, 60000)

    def test_el_gancho_pasa_el_permiso_de_foco_con_los_atajos(self):
        fuente = (PROYECTO / "asistente" / "teclado.py").read_text(encoding="utf-8")
        self.assertIn("foco.permitir_primer_plano()", fuente)

    def test_atajo_consola_es_rapido(self):
        # El detector (lo que corre dentro del gancho) debe tardar muy poco.
        import time

        d = teclado.Detector()
        d.atajos = {0x7B: "atajo_consola"}
        inicio = time.perf_counter()
        for i in range(1000):
            d.evento(0xA3, True, i * 1000)
            acciones, _ = d.evento(0x7B, True, i * 1000 + 10)
            d.evento(0x7B, False, i * 1000 + 20)
            d.evento(0xA3, False, i * 1000 + 30)
        self.assertEqual(acciones, ["atajo_consola"])
        self.assertLess((time.perf_counter() - inicio) / 1000, 0.002)


# ---------------------------------------------------------------- 3. certificados

class PruebaCertificados(unittest.TestCase):
    def test_contexto_siempre_verifica(self):
        c = red.crear_contexto()
        self.assertEqual(c.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(c.check_hostname)

    def test_contexto_incluye_certifi(self):
        import certifi

        c = red.crear_contexto()
        self.assertGreater(len(c.get_ca_certs()), 100)
        self.assertTrue(Path(certifi.where()).exists())

    def test_actualizaciones_usa_el_mismo_contexto(self):
        from asistente import actualizaciones

        self.assertIs(actualizaciones.contexto_seguro(), red.contexto_seguro())

    def test_todas_las_conexiones_usan_red(self):
        for archivo in ("wikipedia.py", "diccionario.py", "diccionario_local.py", "servicios.py"):
            with self.subTest(archivo=archivo):
                fuente = (PROYECTO / "asistente" / archivo).read_text(encoding="utf-8")
                self.assertIn("red.abrir(", fuente)
                self.assertNotIn("urllib.request.urlopen(", fuente)

    def test_abrir_pasa_el_contexto(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            red.abrir("https://ejemplo.invalid", 5)
        self.assertIs(abrir.call_args.kwargs["context"], red.contexto_seguro())


# ---------------------------------------------------------------- 5b. cambio rápido

from asistente import atajos, cambio_rapido, sistema, sonidos, textos, tutorial  # noqa: E402

MICS = [("{m1}", "Varios micrófonos (Realtek High Definition Audio)"),
        ("{m2}", "Micrófono (USB Audio Device)"),
        ("{m3}", "Auriculares con micrófono (Bluetooth Hands-Free)")]
MICS_KURUF = ["Varios micrófonos (Realtek High", "Micrófono (USB Audio Device)",
              "Auriculares con micrófono (Blue"]
SALIDAS = [("{s1}", "Altavoces (Realtek High Definition Audio)"),
           ("{s2}", "Auriculares (USB Audio Device)"),
           ("{s3}", "TV Samsung (NVIDIA High Definition Audio)")]


class MedidorDePrueba:
    falla = set()
    mudos = set()

    def __init__(self, nombre=""):
        self.nombre = nombre
        self.maximo = 0.0

    def abrir(self):
        if self.nombre in MedidorDePrueba.falla:
            return False
        self.maximo = 0.0 if self.nombre in MedidorDePrueba.mudos else 0.2
        return True

    def cerrar(self):
        pass


class PruebaCambioRapido(unittest.TestCase):
    def setUp(self):
        textos.usar("es")
        self.n = nuevo_nucleo({("microfono", "nombre"): MICS_KURUF[0]})
        self.n.enviados = []
        self.n.enviar = lambda tipo, dato=None: self.n.enviados.append((tipo, dato))
        self.defecto_salida = list(SALIDAS[0])
        MedidorDePrueba.falla, MedidorDePrueba.mudos = set(), set()
        parches = [
            mock.patch.object(sistema, "dispositivos",
                              side_effect=lambda flujo: list(MICS if flujo == sistema.ENTRADA else SALIDAS)),
            mock.patch.object(sistema, "predeterminado",
                              side_effect=lambda flujo: MICS[0] if flujo == sistema.ENTRADA
                              else tuple(self.defecto_salida)),
            mock.patch.object(sistema, "cambiar_predeterminado", side_effect=self._cambiar),
            mock.patch("asistente.escuchar.listar_microfonos", return_value=list(MICS_KURUF)),
            mock.patch("asistente.microfono.Medidor", MedidorDePrueba),
            mock.patch.object(cambio_rapido, "SEGUNDOS_MEDIR", 0.01),
            mock.patch.object(threading_mod.Thread, "start", lambda hilo: hilo.run()),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)
        self.cambio = self.n.cambio_rapido()

    def _cambiar(self, ident):
        for s in SALIDAS:
            if s[0] == ident:
                self.defecto_salida = list(s)

    def dichos(self):
        return self.n.voz.dichos + [d for tipo, d in self.n.enviados if tipo == "decir"]

    def test_siguiente_y_anterior_dan_la_vuelta(self):
        f = cambio_rapido.siguiente_indice
        self.assertEqual(f(0, 3, 1), 1)
        self.assertEqual(f(2, 3, 1), 0)
        self.assertEqual(f(0, 3, -1), 2)
        self.assertEqual(f(None, 3, 1), 0)
        self.assertEqual(f(None, 3, -1), 2)
        self.assertIsNone(f(None, 0, 1))

    def test_nombre_cortado_de_windows_coincide(self):
        self.assertTrue(cambio_rapido.coinciden(MICS_KURUF[0], MICS[0][1]))
        self.assertFalse(cambio_rapido.coinciden(MICS_KURUF[1], MICS[0][1]))
        self.assertEqual(cambio_rapido.nombre_para_kuruf(MICS[2][1], MICS_KURUF), MICS_KURUF[2])

    def test_control_m_pasa_al_siguiente_lo_dice_y_lo_guarda(self):
        self.assertEqual(self.cambio.microfono(1), 2)
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])
        self.assertIn("cambio_dispositivo", self.n.sonidos.tocados)
        self.assertTrue(any(d.startswith("Micrófono 2, ") for d in self.dichos()))
        self.assertFalse(any("no funciona" in d for d in self.dichos()))

    def test_al_llegar_al_ultimo_vuelve_al_primero(self):
        self.n.config.set("microfono", "nombre", MICS_KURUF[2])
        self.assertEqual(self.cambio.microfono(1), 1)
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[0])

    def test_shift_vuelve_al_anterior(self):
        self.assertEqual(self.cambio.microfono(-1), 3)

    def test_si_no_funciona_se_queda_y_avisa(self):
        MedidorDePrueba.falla = {MICS_KURUF[1]}
        self.assertEqual(self.cambio.microfono(1), 2)
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])  # no salta solo
        aviso = [d for d in self.dichos() if "no funciona" in d]
        self.assertEqual(len(aviso), 1)
        self.assertIn("Micrófono 2 no funciona; aprieta Control derecho más M", aviso[0])

    def test_si_no_capta_sonido_avisa(self):
        MedidorDePrueba.mudos = {MICS_KURUF[1]}
        self.cambio.microfono(1)
        self.assertTrue(any("no capta sonido" in d for d in self.dichos()))
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])

    def test_sin_microfonos_lo_dice_una_vez(self):
        with mock.patch.object(sistema, "dispositivos", return_value=[]):
            self.assertIsNone(self.cambio.microfono(1))
        self.assertEqual(self.dichos(), ["No hay ningún micrófono conectado."])
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[0])

    def test_error_del_sistema_no_cierra_kuruf(self):
        with mock.patch.object(sistema, "dispositivos", side_effect=OSError("COM")):
            self.assertIsNone(self.cambio.microfono(1))
            self.assertIsNone(self.cambio.salida(1))

    def test_f9_cambia_la_salida_de_windows(self):
        self.assertEqual(self.cambio.salida(1), 2)
        self.assertEqual(self.defecto_salida[0], "{s2}")
        self.assertTrue(any(d.startswith("Salida 2, ") for d in self.dichos()))
        self.assertIn("cambio_dispositivo", self.n.sonidos.tocados)
        self.assertEqual(self.cambio.salida(-1), 1)
        self.assertEqual(self.cambio.salida(-1), 3)

    def test_salida_que_no_funciona_lo_dice(self):
        with mock.patch.object(sistema, "cambiar_predeterminado", side_effect=OSError("no")):
            self.assertEqual(self.cambio.salida(1), 2)
        self.assertTrue(any("La salida 2 no funciona" in d for d in self.dichos()))

    def test_atajos_desde_el_nucleo(self):
        self.n.manejar("tecla", "atajo_microfono")
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[1])
        self.n.manejar("tecla", "atajo_microfono_anterior")
        self.assertEqual(self.n.config.get("microfono", "nombre"), MICS_KURUF[0])
        self.n.manejar("tecla", "atajo_salida")
        self.assertEqual(self.defecto_salida[0], "{s2}")
        self.n.manejar("tecla", "atajo_salida_anterior")
        self.assertEqual(self.defecto_salida[0], "{s1}")


class PruebaAtajosNuevos(unittest.TestCase):
    def detector(self):
        from asistente.configuracion import Configuracion

        d = teclado.Detector()
        d.atajos = atajos.mapa(Configuracion(Path(DATOS) / "config-atajos-029.ini"))
        return d

    def pulsar(self, d, vk, shift=False):
        d.evento(0xA3, True, 0)
        if shift:
            d.evento(0xA0, True, 5)
        acciones, bloquear = d.evento(vk, True, 10)
        d.evento(vk, False, 20)
        if shift:
            d.evento(0xA0, False, 25)
        d.evento(0xA3, False, 30)
        return acciones, bloquear

    def test_teclas_por_defecto(self):
        self.assertEqual(atajos.ATAJOS["microfono"][1], "m")
        self.assertEqual(atajos.ATAJOS["salida"][1], "f9")
        self.assertNotEqual(atajos.ATAJOS["salida"][1], "s")  # Control + S es guardar

    def test_control_m_y_shift(self):
        d = self.detector()
        self.assertEqual(self.pulsar(d, ord("M")), (["atajo_microfono"], True))
        self.assertEqual(self.pulsar(d, ord("M"), shift=True), (["atajo_microfono_anterior"], True))

    def test_control_f9_y_shift(self):
        d = self.detector()
        self.assertEqual(self.pulsar(d, 0x78), (["atajo_salida"], True))
        self.assertEqual(self.pulsar(d, 0x78, shift=True), (["atajo_salida_anterior"], True))

    def test_shift_q_sigue_cerrando_y_shift_con_otros_atajos_no(self):
        d = self.detector()
        self.assertEqual(self.pulsar(d, ord("Q"), shift=True)[0], ["cerrar"])
        self.assertEqual(self.pulsar(d, 0x7B, shift=True)[0], [])  # Shift + F12 no abre la consola

    def test_se_pueden_cambiar_en_la_configuracion(self):
        from asistente.configuracion import Configuracion

        c = Configuracion(Path(DATOS) / "config-atajos-029b.ini")
        c.set("atajos", "microfono", "k")
        c.set("atajos", "salida", "f8")
        m = atajos.mapa(c)
        self.assertEqual(m[ord("K")], "atajo_microfono")
        self.assertEqual(m[0x77], "atajo_salida")

    def test_textos_en_los_dos_idiomas(self):
        claves = ["atajo.microfono", "atajo.salida", "sonidoid.cambio_dispositivo", "rapido.microfono",
                  "rapido.microfono_no_funciona", "rapido.microfono_no_capta", "rapido.sin_microfonos",
                  "rapido.salida", "rapido.salida_no_funciona", "rapido.sin_salidas",
                  "tutorial.paso_dispositivos", "ayuda.novedades_029", "ayuda.administrador"]
        for idioma in ("es", "en"):
            textos.usar(idioma)
            for clave in claves:
                with self.subTest(idioma=idioma, clave=clave):
                    self.assertNotEqual(textos.t(clave), clave)
        textos.usar("en")
        self.assertIn("Microphone 2", textos.t("rapido.microfono", n=2, nombre="USB"))
        textos.usar("es")

    def test_en_el_tutorial_y_en_la_ayuda(self):
        from asistente.configuracion import Configuracion

        c = Configuracion(Path(DATOS) / "config-atajos-029c.ini")
        texto = tutorial.texto_completo(c)
        self.assertIn("Control derecho más M", texto)
        self.assertIn("Control derecho más F9", texto)
        n = nuevo_nucleo()
        ayuda = n.acciones.recomendaciones_029("Control derecho")
        self.assertIn("Control derecho más M", ayuda)
        self.assertIn("administrador", ayuda)
        self.assertIn("NVDA", ayuda)

    def test_sonido_de_cambio_de_dispositivo(self):
        self.assertIn("cambio_dispositivo", sonidos.IDENTIFICABLES)
        self.assertGreater(len(sonidos.muestras_identificable("cambio_dispositivo")), 1000)


# ---------------------------------------------------------------- 4 y 5. instalador

class PruebaInstalador029(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")

    def test_al_actualizar_no_pregunta_el_idioma(self):
        self.assertIn("function IdiomaAnterior: String;", self.iss)
        self.assertIn("Idioma := IdiomaAnterior;", self.iss)
        self.assertIn("'Inno Setup: Language'", self.iss)
        self.assertIn("Kuruf\\config.ini", self.iss)
        # Solo pregunta si no había uno elegido.
        i = self.iss.index("Idioma := IdiomaAnterior;")
        self.assertIn("Idioma := ElegirIdioma;", self.iss[i:i + 120])

    def test_cierra_kuruf_solo_y_lo_vuelve_a_abrir(self):
        self.assertIn("function PrepareToInstall(", self.iss)
        self.assertIn("KurufCerrado := CerrarKuruf;", self.iss)
        self.assertIn("WM_ENDSESSION", self.iss)
        self.assertIn("or KurufCerrado", self.iss)  # DebeReabrir
        for idioma in ("es", "en"):
            self.assertRegex(self.iss, rf"\n{idioma}\.CierroKuruf=.+")

    def test_no_cierra_a_la_fuerza(self):
        self.assertNotIn("taskkill", self.iss.lower())
        self.assertNotIn("TerminateProcess", self.iss)


if __name__ == "__main__":
    unittest.main()
