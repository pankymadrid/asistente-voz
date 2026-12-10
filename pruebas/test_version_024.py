# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.4 (version-0.2.4.md): idioma (español e
inglés), botón desinstalar con confirmación, tutorial con los atajos configurados,
Control derecho + T y versión portable (sin tocar %APPDATA%).

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import configparser
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import RCTRL, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import atajos, textos, tutorial  # noqa: E402
from asistente import configuracion as cfg  # noqa: E402
from asistente.configuracion import PROYECTO, Configuracion  # noqa: E402
from asistente.entender import Entendedor  # noqa: E402
from asistente.teclado import Detector  # noqa: E402

EN_WINDOWS = sys.platform == "win32"
_app = None


def app_wx():
    """Una sola aplicación wx para todas las pruebas de ventanas."""
    global _app
    import wx

    if _app is None:
        _app = wx.App()
    return _app


def config_nueva(ajustes=None):
    c = Configuracion(Path(tempfile.mkdtemp()) / "config.ini")
    for (seccion, clave), valor in (ajustes or {}).items():
        c.set(seccion, clave, valor)
    return c


class EnIdioma:
    """with EnIdioma("en"): ... y al salir vuelve al español."""

    def __init__(self, idioma):
        self.idioma = idioma

    def __enter__(self):
        textos.usar(self.idioma)

    def __exit__(self, *exc):
        textos.usar("es")


# ---------------------------------------------------------------- versión

class PruebaVersion(unittest.TestCase):
    def test_version(self):
        from asistente import VERSION

        self.assertRegex(VERSION, r"^0\.2\.([4-9]|\d\d)$")  # 0.2.5 sube la versión; 0.2.10: dos cifras


# ---------------------------------------------------------------- idioma

class PruebaIdioma(unittest.TestCase):
    def test_idioma_guardado_y_leido(self):
        from asistente.principal import leer_idioma_instalador

        c = config_nueva()
        self.assertEqual(c.get("general", "idioma"), "es")  # por defecto, español
        archivo = cfg.carpeta_datos() / "idioma.txt"
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text("en\n", encoding="utf-8")
        self.assertEqual(leer_idioma_instalador(c), "en")
        self.assertFalse(archivo.exists())  # se borra, como instalacion.txt
        self.assertEqual(Configuracion(c.archivo).get("general", "idioma"), "en")  # quedó en config.ini
        archivo.write_text("klingon", encoding="utf-8")
        self.assertIsNone(leer_idioma_instalador(c))
        self.assertFalse(archivo.exists())
        self.assertEqual(c.get("general", "idioma"), "en")
        self.assertIsNone(leer_idioma_instalador(c))  # sin archivo, no hace nada

    def test_idioma_malo_en_config(self):
        c = config_nueva({("general", "idioma"): "fr"})
        self.assertEqual(c.get("general", "idioma"), "es")

    def test_textos_en_los_dos_idiomas(self):
        self.assertEqual(textos.t("nucleo.listo"), "Kuruf listo.")
        with EnIdioma("en"):
            self.assertEqual(textos.t("nucleo.listo"), "Kuruf ready.")
            self.assertEqual(textos.t("nucleo.no_conozco", texto="x"), "I heard: x. I don't know that command.")
            self.assertEqual(textos.tecla("control_derecho"), "Right Control")
        self.assertEqual(textos.tecla("control_derecho"), "Control derecho")
        self.assertEqual(textos.t("no.existe"), "no.existe")
        textos.usar("fr")  # idioma desconocido: español
        self.assertEqual(textos.actual(), "es")

    def leer_ini(self, nombre):
        cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
        cp.optionxform = str
        cp.read(PROYECTO / nombre, encoding="utf-8-sig")
        return {k: v for s in cp.sections() for k, v in cp.items(s)}

    def test_cada_texto_existe_en_ingles(self):
        es, en = self.leer_ini("textos_es.ini"), self.leer_ini("textos_en.ini")
        self.assertGreater(len(es), 100)
        faltan = sorted(set(es) - set(en))
        self.assertEqual(faltan, [], "Textos sin traducir al inglés")
        for clave in es:  # las mismas {llaves} en los dos idiomas
            self.assertEqual(sorted(re.findall(r"{(\w+)}", es[clave])), sorted(re.findall(r"{(\w+)}", en[clave])),
                             clave)

    def test_cada_clave_del_codigo_existe(self):
        es = self.leer_ini("textos_es.ini")
        usadas = set()
        for archivo in (PROYECTO / "asistente").glob("*.py"):
            usadas |= set(re.findall(r"""\bt\(\s*['"]([a-z_]+\.[a-z_0-9.]+)['"]""", archivo.read_text(encoding="utf-8")))
        self.assertGreater(len(usadas), 100)
        self.assertEqual(sorted(usadas - set(es)), [])

    def test_ordenes_en_ingles(self):
        e = Entendedor(PROYECTO / "ordenes_en.ini")
        casos = {"what time is it": "hora", "what day is it": "dia", "read the title": "titulo",
                 "help": "ayuda", "where am i": "donde", "open the settings": "configuracion",
                 "tutorial": "tutorial", "volume up": "subir_volumen", "close the assistant": "salir"}
        for texto, clave in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(e.entender(texto).orden.clave, clave)
        i = e.entender("open notepad")
        self.assertEqual((i.orden.clave, i.parametro), ("abrir", "notepad"))
        i = e.entender("open the calculator")
        self.assertEqual((i.orden.clave, i.parametro), ("abrir", "calculator"))

    def test_modelo_y_ordenes_por_idioma(self):
        self.assertEqual(cfg.ordenes_para("en").name, "ordenes_en.ini")
        self.assertEqual(cfg.ordenes_para("es").name, "ordenes.ini")
        self.assertEqual(cfg.modelo_para("es").name, "vosk-model-small-es-0.42")
        en = cfg.modelo_para("en")
        if (PROYECTO / "modelos" / "vosk-model-small-en-us-0.15").exists():
            self.assertEqual(en.name, "vosk-model-small-en-us-0.15")
        else:  # sin el modelo en inglés, usa el del español
            self.assertEqual(en.name, "vosk-model-small-es-0.42")

    def test_nucleo_en_ingles(self):
        n = nuevo_nucleo({("general", "saludo"): False})
        with EnIdioma("en"):
            n.entendedor = Entendedor(PROYECTO / "ordenes_en.ini", nombres_usuario=n.config.nombres)
            n.procesar_escrito("what time is it")
            self.assertTrue(n.voz.dichos[-1].startswith("It's "), n.voz.dichos[-1])
            n.procesar_escrito("bla bla bla")
            self.assertIn("I don't know that command", n.voz.dichos[-1])
            self.assertEqual(n.saludo_inicial(), "Kuruf ready.")
            self.assertEqual(n.despedida(), "Goodbye.")

    def test_cambiar_idioma(self):
        n = nuevo_nucleo()
        try:
            n.cambiar_idioma("en")
            self.assertEqual(textos.actual(), "en")
            self.assertEqual(n.entendedor.archivo.name, "ordenes_en.ini")
            self.assertEqual(n.entendedor.entender("what time is it").orden.clave, "hora")
            n.cambiar_idioma("es")
            self.assertEqual(n.entendedor.entender("qué hora es").orden.clave, "hora")
        finally:
            textos.usar("es")

    def test_elegir_idioma_portable(self):
        app_wx()
        from asistente.ventanas_herramientas import PREGUNTA_IDIOMA, ElegirIdioma

        self.assertIn("Español: aprieta 1", PREGUNTA_IDIOMA)
        self.assertIn("English: press 2", PREGUNTA_IDIOMA)
        d = ElegirIdioma(None, "es")
        d.elegir("en")
        self.assertEqual(d.idioma, "en")
        d.Destroy()


# ---------------------------------------------------------------- portable

class PruebaPortable(unittest.TestCase):
    def setUp(self):
        self.carpeta = Path(tempfile.mkdtemp(prefix="portable-"))
        self.appdata = Path(tempfile.mkdtemp(prefix="appdata-"))
        self.parches = [mock.patch.object(cfg, "PROYECTO", self.carpeta),
                        mock.patch.dict(os.environ, {"APPDATA": str(self.appdata)})]
        for p in self.parches:
            p.start()
        self.datos_prueba = os.environ.pop("ASISTENTE_DATOS", None)

    def tearDown(self):
        if self.datos_prueba is not None:
            os.environ["ASISTENTE_DATOS"] = self.datos_prueba
        for p in reversed(self.parches):
            p.stop()

    def test_sin_portable_ini_usa_appdata(self):
        self.assertFalse(cfg.es_portable())
        if EN_WINDOWS:
            self.assertEqual(cfg.carpeta_datos(), self.appdata / "Kuruf")  # 0.2.5

    def test_carpeta_datos_junto_al_programa(self):
        (self.carpeta / "portable.ini").write_text("[portable]\n", encoding="utf-8")
        self.assertTrue(cfg.es_portable())
        self.assertEqual(cfg.carpeta_datos(), self.carpeta / "datos")
        c = Configuracion()
        c.set("perfil", "nombre", "Panky")
        c.guardar()
        self.assertTrue((self.carpeta / "datos" / "config.ini").exists())
        self.assertEqual(list(self.appdata.iterdir()), [])  # nada en %APPDATA%

    def test_no_toca_appdata_ni_el_registro(self):
        """Con portable.ini, el arranque no escribe en %APPDATA% ni activa el inicio automático."""
        (self.carpeta / "portable.ini").write_text("[portable]\n", encoding="utf-8")
        from asistente import principal

        c = Configuracion()
        c.set("general", "iniciar_al_encender", True)
        c.guardar()
        with mock.patch.object(principal.inicio_automatico, "aplicar") as aplicar, \
                mock.patch("asistente.bandeja.AppAsistente") as app, \
                mock.patch.object(principal, "ya_esta_abierto", return_value=False), \
                mock.patch.object(principal, "Sonidos"), mock.patch.object(principal, "Voz"):
            principal.main([])
            import logging

            raiz = logging.getLogger()
            for m in list(raiz.handlers):  # el registro quedó en datos\asistente.log: se cierra
                if getattr(m, "baseFilename", "").startswith(str(self.carpeta)):
                    raiz.removeHandler(m)
                    m.close()
        aplicar.assert_not_called()
        self.assertTrue(app.called)
        self.assertTrue((self.carpeta / "datos" / "asistente.log").exists())
        self.assertEqual(list(self.appdata.iterdir()), [])

    def test_codigo_que_escribe_en_el_computador(self):
        """Revisión con grep: el registro solo se escribe en inicio_automatico.py, y ese
        módulo solo se usa cuando no es portable."""
        escriben = []
        for archivo in (PROYECTO / "asistente").glob("*.py"):
            texto = archivo.read_text(encoding="utf-8")
            if re.search(r"SetValueEx|CreateKey|DeleteValue", texto):
                escriben.append(archivo.name)
        self.assertEqual(escriben, ["inicio_automatico.py"])
        for nombre in ("principal.py", "bandeja.py"):
            texto = (PROYECTO / "asistente" / nombre).read_text(encoding="utf-8")
            for linea in texto.splitlines():
                if "inicio_automatico.aplicar(" in linea:
                    self.assertTrue("es_portable" in linea or "es_portable" in texto, nombre)

    def test_casilla_iniciar_desactivada_en_portable(self):
        (self.carpeta / "portable.ini").write_text("[portable]\n", encoding="utf-8")
        app_wx()
        from asistente.ventana_config import VentanaConfiguracion

        c = Configuracion()
        c.set("general", "iniciar_al_encender", True)
        v = VentanaConfiguracion(None, c)
        self.assertFalse(v.iniciar.IsEnabled())
        v.guardar_en(c)
        self.assertFalse(c.get("general", "iniciar_al_encender"))
        v.Destroy()

    def test_borrar_datos_portable(self):
        from asistente.ventanas_herramientas import borrar_datos_personales

        datos = self.carpeta / "datos"
        datos.mkdir()
        (datos / "config.ini").write_text("x", encoding="utf-8")
        otra = self.carpeta / "otra"
        otra.mkdir()
        self.assertFalse(borrar_datos_personales(otra))  # solo borra la carpeta "datos" del programa
        self.assertTrue(otra.exists())
        self.assertTrue(borrar_datos_personales(datos))
        self.assertFalse(datos.exists())


# ---------------------------------------------------------------- desinstalar

class PruebaDesinstalar(unittest.TestCase):
    def setUp(self):
        app_wx()
        from asistente import ventanas_herramientas

        self.vh = ventanas_herramientas
        self.c = config_nueva()

    def test_pregunta_antes(self):
        hechos = []
        with mock.patch.object(self.vh, "preguntar_seguro", return_value=False) as pregunta, \
                mock.patch.object(self.vh.subprocess, "Popen") as popen:
            self.assertFalse(self.vh.desinstalar(None, self.c, None, hechos.append))
        pregunta.assert_called_once()
        texto, titulo, si, no = pregunta.call_args[0][1:5]
        self.assertEqual(texto, "¿Seguro que quieres desinstalar Kuruf?")
        hablada = pregunta.call_args[0][7]
        self.assertIn("Control derecho más Enter para aceptar, Control derecho más Escape para cancelar", hablada)
        popen.assert_not_called()
        self.assertEqual(hechos, [])

    def test_instalado_abre_el_desinstalador_y_cierra(self):
        hechos = []
        ruta = Path(tempfile.mkdtemp()) / "unins000.exe"
        with mock.patch.object(self.vh, "preguntar_seguro", return_value=True), \
                mock.patch.object(self.vh, "desinstalador", return_value=ruta), \
                mock.patch.object(self.vh.cfg, "es_portable", return_value=False), \
                mock.patch.object(self.vh.sys, "platform", "win32"), \
                mock.patch.object(self.vh.subprocess, "Popen") as popen:
            self.assertTrue(self.vh.desinstalar(None, self.c, None, hechos.append))
        popen.assert_called_once_with([str(ruta)])
        self.assertEqual(hechos, ["Cierro Kuruf para que se pueda desinstalar."])

    def test_portable_ofrece_borrar_datos(self):
        hechos = []
        respuestas = iter([True, True])
        with mock.patch.object(self.vh, "preguntar_seguro", side_effect=lambda *a, **k: next(respuestas)) as p, \
                mock.patch.object(self.vh.cfg, "es_portable", return_value=True), \
                mock.patch.object(self.vh, "borrar_datos_personales") as borrar, \
                mock.patch.object(self.vh.subprocess, "Popen") as popen:
            self.assertTrue(self.vh.desinstalar(None, self.c, None, hechos.append))
        self.assertEqual(p.call_count, 2)
        self.assertIn("basta con borrar su carpeta del pendrive", p.call_args_list[1][0][1])
        borrar.assert_called_once()
        popen.assert_not_called()
        self.assertEqual(len(hechos), 1)

    def test_ventana_pregunta_foco_en_no_y_teclas(self):
        n = nuevo_nucleo()
        d = self.vh.PreguntaSegura(None, "¿Seguro?", "Desinstalar", "&Sí", "&No", self.c, n)
        self.assertIs(d.FindFocus(), d.no)
        # Control derecho + Enter (lo manda el núcleo) responde "sí" a la ventana.
        respuestas = []
        n.ventana_pregunta = respuestas.append
        n.manejar("tecla", "confirmar")
        n.manejar("tecla", "cancelar")
        n.manejar("tecla", "atajo_cerrar")
        self.assertEqual(respuestas, [True, False, False])
        n.ventana_pregunta = None
        d.Destroy()

    def test_boton_en_la_configuracion(self):
        from asistente.ventana_config import VentanaConfiguracion

        v = VentanaConfiguracion(None, self.c)
        etiquetas = [h.GetLabel() for h in v.panel.GetChildren()]
        self.assertIn("&Desinstalar Kuruf...", etiquetas)
        i_ayuda = etiquetas.index("Ayuda y contacto (F1)...")
        self.assertEqual(etiquetas[i_ayuda + 1], "&Desinstalar Kuruf...")  # justo después
        with mock.patch("asistente.ventanas_herramientas.desinstalar") as desinstalar:
            v._desinstalar(None)
        desinstalar.assert_called_once()  # la misma función que en Ayuda y contacto
        v.Destroy()
        with EnIdioma("en"):
            v = VentanaConfiguracion(None, self.c)
            self.assertIn("&Uninstall Kuruf...", [h.GetLabel() for h in v.panel.GetChildren()])
            v.Destroy()

    def test_sigue_en_ayuda_y_contacto(self):
        a = self.vh.AyudaContacto(None, self.c)
        etiquetas = [h.GetLabel() for h in a.GetChildren()[0].GetChildren()]
        self.assertIn("Desinstalar el &programa...", etiquetas)
        with mock.patch.object(self.vh, "desinstalar") as desinstalar:
            a._desinstalar(None)
        desinstalar.assert_called_once()
        a.Destroy()


# ---------------------------------------------------------------- tutorial

class PruebaTutorial(unittest.TestCase):
    def test_texto_con_los_atajos_configurados(self):
        c = config_nueva()
        texto = tutorial.texto_completo(c)
        self.assertTrue(texto.startswith("Bienvenido a Kuruf, tu asistente de voz."))
        for frase in ("Control derecho más F12 abre la consola", "Control derecho más F11 te dice qué programa",
                      "Control derecho más R lee recomendaciones", "Control derecho más T abre de nuevo este tutorial",
                      "Control derecho más Shift más Q cierra Kuruf", "Prueba ahora diciendo: hola",
                      "Los atajos se pueden cambiar en la configuración"):
            self.assertIn(frase, texto)
        # Si la persona cambió un atajo, el tutorial dice el nuevo.
        c.set("atajos", "consola", "f9")
        c.set("atajos", "tutorial", "desactivado")
        texto = tutorial.texto_completo(c)
        self.assertIn("Control derecho más F9 abre la consola", texto)
        self.assertNotIn("más F12", texto)
        self.assertIn("ahora está desactivado", texto)
        c.set("teclado", "tecla", "control_izquierdo")
        self.assertIn("Control izquierdo más F9", tutorial.texto_completo(c))

    def test_tutorial_en_ingles(self):
        with EnIdioma("en"):
            texto = tutorial.texto_completo(config_nueva())
        self.assertTrue(texto.startswith("Welcome to Kuruf, your voice assistant."))
        self.assertIn("Right Control plus F12 opens the console", texto)
        self.assertIn("Right Control plus T opens this tutorial again", texto)

    def test_pasos_numerados(self):
        pasos = tutorial.pasos(config_nueva())
        self.assertEqual(len(pasos), 22)  # 0.2.10: volumen, lugares y diálogos. 0.2.9: micrófono y salida. 0.2.8: cuatro pasos más. Antes: introducción, 11 pasos y dos cierres (0.2.6: dictar, novedades y configuración avanzada)
        self.assertTrue(pasos[1].startswith("1. Para dar una orden con la voz"))
        self.assertTrue(pasos[9].startswith("9. "))

    def test_abre_al_iniciar_si_la_casilla_no_esta_marcada(self):
        c = config_nueva()
        self.assertTrue(tutorial.debe_mostrar_al_iniciar(c))  # por defecto: cada vez que arranca
        c.set("tutorial", "mostrar_al_iniciar", False)  # marcó "No volver a mostrar"
        self.assertFalse(tutorial.debe_mostrar_al_iniciar(c))
        self.assertTrue(tutorial.debe_mostrar_al_iniciar(c, pedido=True))  # el instalador lo pide

    def test_ventana_tab_y_casilla_se_guarda(self):
        app_wx()
        from asistente.ventanas_herramientas import Tutorial

        c = config_nueva()
        d = Tutorial(None, c)
        self.assertEqual(len(d.cuadros), 22)  # 0.2.10: tres más. 0.2.9: uno más. 0.2.6: tres partes más; 0.2.8: cuatro más
        for cuadro, paso in zip(d.cuadros, tutorial.pasos(c)):
            self.assertTrue(cuadro.AcceptsFocusFromKeyboard())  # Tab pasa por cada paso
            self.assertEqual(cuadro.GetValue(), paso)  # con el paso completo
        self.assertIs(d.FindFocus(), d.cuadros[0])
        self.assertEqual(d.no_mostrar.GetLabel(), "&No volver a mostrar este tutorial al iniciar")
        self.assertFalse(d.no_mostrar.GetValue())
        d.no_mostrar.SetValue(True)
        d.guardar_casilla()
        self.assertFalse(Configuracion(c.archivo).get("tutorial", "mostrar_al_iniciar"))  # guardado en config.ini
        d.Destroy()
        d = Tutorial(None, c)
        self.assertTrue(d.no_mostrar.GetValue())
        d.no_mostrar.SetValue(False)
        d.guardar_casilla()
        self.assertTrue(Configuracion(c.archivo).get("tutorial", "mostrar_al_iniciar"))
        d.Destroy()

    def test_orden_de_tab(self):
        """Los pasos, la casilla y los botones, en orden, todos alcanzables con Tab."""
        app_wx()
        import wx

        from asistente.ventanas_herramientas import Tutorial

        d = Tutorial(None, config_nueva())
        enfocables = [h for h in d.GetChildren()[0].GetChildren() if h.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables[:22], d.cuadros)  # 0.2.10: tres pasos más. 0.2.9: un paso más
        self.assertIs(enfocables[22], d.no_mostrar)
        self.assertEqual([b.GetLabel() for b in enfocables[23:]], ["&Leer de nuevo", "&Practicar ahora", "&Cerrar"])
        self.assertEqual(enfocables[-1].GetId(), wx.ID_CANCEL)  # Escape cierra
        d.Destroy()

    def test_casilla_en_la_configuracion(self):
        app_wx()
        from asistente.ventana_config import VentanaConfiguracion

        c = config_nueva()
        v = VentanaConfiguracion(None, c)
        self.assertFalse(v.no_mostrar_tutorial.GetValue())
        v.no_mostrar_tutorial.SetValue(True)
        v.guardar_en(c)
        self.assertFalse(c.get("tutorial", "mostrar_al_iniciar"))
        v.Destroy()
        v = VentanaConfiguracion(None, c)
        self.assertTrue(v.no_mostrar_tutorial.GetValue())
        v.no_mostrar_tutorial.SetValue(False)  # se vuelve a activar desde la configuración
        v.guardar_en(c)
        self.assertTrue(c.get("tutorial", "mostrar_al_iniciar"))
        v.Destroy()

    def test_primero_saluda_y_despues_el_tutorial(self):
        n = nuevo_nucleo({("general", "saludo"): False})
        abierto = []
        n.al_listo = lambda: abierto.append(list(n.voz.dichos))
        self.assertFalse(n.saludo_dicho.is_set())
        n.manejar("listo")
        self.assertTrue(n.saludo_dicho.is_set())
        self.assertEqual(abierto, [["Kuruf listo."]])  # el saludo ya se dijo

    def test_practicar(self):
        n = nuevo_nucleo()
        n.manejar("practicar")
        self.assertIn("di: hola", n.voz.dichos[-1])
        n.procesar_escrito("chao")
        self.assertIn("Prueba otra vez diciendo: hola", n.voz.dichos[-1])
        n.procesar_escrito("hola")
        self.assertTrue(n.voz.dichos[-1].startswith("¡Muy bien! Funcionó"))
        n.procesar_escrito("qué hora es")  # después de practicar, todo sigue normal
        self.assertTrue(n.voz.dichos[-1].startswith(("Son las", "Es la")))

    def test_orden_de_voz(self):
        n = nuevo_nucleo()
        for frase in ("tutorial", "abre el tutorial"):
            n.acciones.anotado.clear()
            n.procesar_escrito(frase)
            self.assertEqual(n.acciones.anotado, [("tutorial", "")], frase)

    def test_en_la_ayuda(self):
        n = nuevo_nucleo()
        n.manejar("tecla", "atajo_recomendaciones")
        self.assertIn("Control derecho más T: abrir el tutorial", n.voz.dichos[-1])
        self.assertIn("El tutorial se abre con Control derecho más T", n.voz.dichos[-1])
        app_wx()
        from asistente.ventanas_herramientas import AyudaContacto

        a = AyudaContacto(None, config_nueva())
        etiquetas = [h.GetLabel() for h in a.GetChildren()[0].GetChildren()]
        self.assertIn("&Tutorial: los comandos básicos...", etiquetas)
        a.Destroy()


# ---------------------------------------------------------------- Control derecho + T

class PruebaAtajoT(unittest.TestCase):
    def test_mapa_y_detector(self):
        c = config_nueva()
        self.assertEqual(atajos.ATAJOS["tutorial"][1], "t")
        d = Detector()
        d.atajos = atajos.mapa(c, {"bloq_mayus"})
        self.assertEqual(d.atajos[0x54], "atajo_tutorial")
        d.evento(RCTRL, True, 1000)
        self.assertEqual(d.evento(0x54, True, 1050), (["atajo_tutorial"], True))  # T, se bloquea
        d.evento(0x54, False, 1060)
        d.evento(RCTRL, False, 1100)
        self.assertEqual(d.evento(0x54, True, 2000), ([], False))  # sin Control derecho, T escribe una t

    def test_configurable(self):
        c = config_nueva({("atajos", "tutorial"): "u"})
        self.assertEqual(atajos.mapa(c, {"bloq_mayus"})[0x55], "atajo_tutorial")
        c.set("atajos", "tutorial", "desactivado")
        self.assertNotIn("atajo_tutorial", atajos.mapa(c, {"bloq_mayus"}).values())

    def test_nucleo_abre_el_tutorial(self):
        n = nuevo_nucleo()
        abierto = []
        n.al_abrir_tutorial = lambda: abierto.append(True)
        n.manejar("tecla", "atajo_tutorial")
        self.assertEqual(abierto, [True])
        self.assertGreater(n.voz.callada, 0)

    def test_titulo_con_nombre_del_programa(self):
        n = nuevo_nucleo()
        with mock.patch("asistente.lectura.donde", return_value=("Brave", "Gmail")):
            n.manejar("tecla", "atajo_titulo")
        self.assertEqual(n.voz.dichos[-1], "Brave: Gmail")
        with mock.patch("asistente.lectura.donde", return_value=("Bloc de notas", "Bloc de notas")):
            n.manejar("tecla", "atajo_titulo")
        self.assertEqual(n.voz.dichos[-1], "Bloc de notas")


# ---------------------------------------------------------------- instalador y construcción

class PruebaInstalador(unittest.TestCase):
    def setUp(self):
        self.iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8")

    def test_dos_idiomas(self):
        self.assertIn('Name: "es"; MessagesFile: "compiler:Languages\\Spanish.isl"', self.iss)
        self.assertIn('Name: "en"; MessagesFile: "compiler:Default.isl"', self.iss)
        self.assertIn("[CustomMessages]", self.iss)
        self.assertIn("Choose your language", self.iss)
        self.assertIn("idioma.txt", self.iss)
        self.assertIn("--tutorial", self.iss)

    def test_cada_mensaje_en_los_dos_idiomas(self):
        es = set(re.findall(r"^es\.(\w+)=", self.iss, re.M))
        en = set(re.findall(r"^en\.(\w+)=", self.iss, re.M))
        self.assertGreater(len(es), 30)
        self.assertEqual(es, en)
        usados = (set(re.findall(r"(?:CustomMessage|Msg1?)\('(\w+)'", self.iss)) |
                  set(re.findall(r"{cm:(\w+)", self.iss)))
        self.assertGreater(len(usados), 30)
        self.assertEqual(sorted(usados - es), [])

    def test_construir_portable(self):
        texto = (PROYECTO / "empaquetar" / "construir_windows.py").read_text(encoding="utf-8")
        self.assertIn("--portable", texto)
        self.assertIn("portable.ini", texto)
        for nombre in ("textos_es.ini", "textos_en.ini", "ordenes_en.ini"):
            self.assertIn(nombre, texto)


if __name__ == "__main__":
    unittest.main()
