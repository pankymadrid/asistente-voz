# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.5 (version-0.2.5.md): nombre provisorio
Kuruf en los textos, copia de los datos desde AsistenteVoz, elección del ícono
según el tema de Windows y la orden "cómo te llamas".

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import configparser
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import NOMBRE, VERSION, icono_tema, inicio_automatico, textos  # noqa: E402
from asistente import configuracion as cfg  # noqa: E402
from asistente.configuracion import PROYECTO  # noqa: E402
from asistente.entender import Entendedor  # noqa: E402

EN_WINDOWS = sys.platform == "win32"
FRASE_NOMBRE = ("Me llamo Kuruf, que viene de kürüf, viento en mapudungun, la lengua mapuche. "
                "Es un nombre provisorio.")


def valores(archivo):
    cp = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    cp.optionxform = str
    cp.read(PROYECTO / archivo, encoding="utf-8-sig")
    return {clave: valor for seccion in cp.sections() for clave, valor in cp.items(seccion)}


class PruebaNombre(unittest.TestCase):
    def test_nombre_y_version(self):
        self.assertEqual(NOMBRE, "Kuruf")
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 5))  # 0.2.6 sigue con Kuruf

    def test_kuruf_listo(self):
        self.assertEqual(textos.t("nucleo.listo"), "Kuruf listo.")
        self.assertTrue(textos.t("principal.modo_texto").startswith("Kuruf listo"))
        try:
            textos.usar("en")
            self.assertEqual(textos.t("nucleo.listo"), "Kuruf ready.")
        finally:
            textos.usar("es")

    def test_textos_sin_el_nombre_viejo(self):
        viejos_es = ("Asistente listo", "el asistente", "del asistente", "al asistente",
                     "AsistenteVoz", "asistente-voz", "Asistente de voz")
        for clave, valor in valores("textos_es.ini").items():
            for viejo in viejos_es:
                with self.subTest(clave=clave, viejo=viejo):
                    self.assertNotIn(viejo, valor)
        for clave, valor in valores("textos_en.ini").items():
            for viejo in ("Assistant ready", "the assistant", "The assistant", "Voice assistant",
                          "asistente-voz"):
                with self.subTest(clave=clave, viejo=viejo):
                    self.assertNotIn(viejo, valor)

    def test_kuruf_en_ventanas_y_tutorial(self):
        for clave in ("config.titulo", "consola.titulo", "cerrar.titulo", "tutorial.titulo",
                      "bandeja.salir", "tutorial.intro", "desinstalar.pregunta"):
            with self.subTest(clave=clave):
                self.assertIn("Kuruf", textos.t(clave, tecla_larga="Control"))
        self.assertIn("apt remove kuruf", textos.t("desinstalar.linux"))

    def test_carpeta_de_datos_se_llama_kuruf(self):
        with mock.patch.dict(os.environ, {"APPDATA": "C:\\datos", "XDG_CONFIG_HOME": "/home/x/.config"}):
            datos = os.environ.pop("ASISTENTE_DATOS", None)
            try:
                nueva, vieja = cfg.carpeta_datos(), cfg.carpeta_datos_vieja()
            finally:
                if datos is not None:
                    os.environ["ASISTENTE_DATOS"] = datos
        if EN_WINDOWS:
            self.assertEqual((nueva.name, vieja.name), ("Kuruf", "AsistenteVoz"))
        else:
            self.assertEqual((nueva.name, vieja.name), ("kuruf", "asistente-voz"))

    def test_inicio_automatico_nombre_nuevo(self):
        self.assertEqual(inicio_automatico.NOMBRE_VALOR, "Kuruf")
        self.assertEqual(inicio_automatico.NOMBRE_VALOR_VIEJO, "AsistenteVozAccesible")
        self.assertEqual(inicio_automatico.ARCHIVO_LINUX.name, "kuruf.desktop")

    def test_activar_quita_la_entrada_vieja(self):
        llamadas = []
        with mock.patch.object(inicio_automatico, "quitar_viejo", lambda: llamadas.append("viejo")), \
                mock.patch.object(inicio_automatico.sys, "platform", "linux"), \
                mock.patch.object(inicio_automatico, "ARCHIVO_LINUX",
                                  Path(tempfile.mkdtemp()) / "autostart" / "kuruf.desktop"):
            inicio_automatico.activar()
            self.assertIn("Name=Kuruf", inicio_automatico.ARCHIVO_LINUX.read_text(encoding="utf-8"))
            inicio_automatico.desactivar()
            self.assertFalse(inicio_automatico.ARCHIVO_LINUX.exists())
        self.assertEqual(llamadas, ["viejo", "viejo"])

    def test_instalador_y_paquetes(self):
        iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")
        # El mismo AppId de siempre: instalar Kuruf encima actualiza la versión anterior.
        self.assertIn("AppId={{B8E2C9A4-5D0F-4A7E-9C1B-3F6A2D8E7C10}", iss)
        for texto in ("AppName=Kuruf", "OutputBaseFilename=Kuruf-{#AppVersion}-instalador",
                      "Compression=lzma2/ultra64", "SolidCompression=yes", "{app}\\Kuruf.exe",
                      "SetupIconFile=..\\iconos\\kuruf.ico", "'AsistenteVozAccesible'", "'Kuruf'",
                      "{userappdata}\\Kuruf"):
            with self.subTest(texto=texto):
                self.assertIn(texto, iss)
        self.assertNotIn("{userappdata}\\AsistenteVoz", iss)
        spec = (PROYECTO / "empaquetar" / "asistente.spec").read_text(encoding="utf-8")
        self.assertIn('name="Kuruf"', spec)
        self.assertIn('name="Kuruf-texto"', spec)

    def test_sin_rutas_de_este_computador(self):
        """Nada del programa ni del empaquetado apunta a C:\\Users\\felip (ni a otro usuario)."""
        archivos = [*(PROYECTO / "asistente").glob("*.py"), *(PROYECTO / "empaquetar").glob("*.*"),
                    *(PROYECTO).glob("*.ini")]
        for archivo in archivos:
            if archivo.suffix.lower() in (".ico", ".pyc"):
                continue
            texto = archivo.read_text(encoding="utf-8-sig", errors="replace").lower()
            with self.subTest(archivo=archivo.name):
                self.assertNotIn("c:\\users\\", texto)
                self.assertNotIn("felip", texto)


class PruebaMigracion(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp(prefix="migrar-"))
        self.vieja = base / "AsistenteVoz"
        self.nueva = base / "Kuruf"
        (self.vieja / "diccionario").mkdir(parents=True)
        (self.vieja / "config.ini").write_text("[perfil]\nnombre = Panky\n", encoding="utf-8")
        (self.vieja / "agenda.json").write_text("[]", encoding="utf-8")
        (self.vieja / "diccionario" / "x.sqlite").write_bytes(b"123")
        (self.vieja / "idioma.txt").write_text("es", encoding="utf-8")

    def test_copia_sin_borrar_la_vieja(self):
        self.nueva.mkdir()
        (self.nueva / "idioma.txt").write_text("en", encoding="utf-8")  # lo acaba de dejar el instalador
        copiados = cfg.migrar_datos_viejos(self.nueva, self.vieja)
        self.assertEqual(copiados, 3)
        self.assertIn("Panky", (self.nueva / "config.ini").read_text(encoding="utf-8"))
        self.assertTrue((self.nueva / "diccionario" / "x.sqlite").exists())
        self.assertEqual((self.nueva / "idioma.txt").read_text(encoding="utf-8"), "en")  # no se pisa
        self.assertTrue((self.nueva / cfg.MARCA_MIGRACION).exists())
        # La carpeta vieja queda igual.
        self.assertEqual(sorted(p.name for p in self.vieja.rglob("*")),
                         ["agenda.json", "config.ini", "diccionario", "idioma.txt", "x.sqlite"])

    def test_una_sola_vez(self):
        self.assertEqual(cfg.migrar_datos_viejos(self.nueva, self.vieja), 4)
        (self.nueva / "config.ini").unlink()
        self.assertIsNone(cfg.migrar_datos_viejos(self.nueva, self.vieja))  # ya está la marca

    def test_no_pisa_una_configuracion_nueva(self):
        self.nueva.mkdir()
        (self.nueva / "config.ini").write_text("[perfil]\nnombre = Otra\n", encoding="utf-8")
        self.assertIsNone(cfg.migrar_datos_viejos(self.nueva, self.vieja))
        self.assertIn("Otra", (self.nueva / "config.ini").read_text(encoding="utf-8"))

    def test_sin_carpeta_vieja(self):
        self.assertIsNone(cfg.migrar_datos_viejos(self.nueva, self.nueva.parent / "no-existe"))
        self.assertFalse(self.nueva.exists())

    def test_portable_o_pruebas_no_migran(self):
        # Con ASISTENTE_DATOS (las pruebas) o en la versión portable no se busca nada en %APPDATA%.
        self.assertTrue(os.environ.get("ASISTENTE_DATOS"))
        self.assertIsNone(cfg.migrar_datos_viejos())


class PruebaIcono(unittest.TestCase):
    def test_eleccion_segun_el_tema(self):
        self.assertEqual(icono_tema.elegir(claro=True, alto_contraste=False), "kuruf-negra.ico")
        self.assertEqual(icono_tema.elegir(claro=False, alto_contraste=False), "kuruf-blanca.ico")
        self.assertEqual(icono_tema.elegir(claro=True, alto_contraste=True), "kuruf-blanca.ico")
        self.assertEqual(icono_tema.elegir(claro=False, alto_contraste=True), "kuruf-blanca.ico")
        self.assertEqual(icono_tema.elegir(claro=None, alto_contraste=False), "kuruf.ico")

    def test_archivo_actual_sigue_al_tema(self):
        with mock.patch.object(icono_tema, "alto_contraste", lambda: False):
            with mock.patch.object(icono_tema, "tema_claro", lambda: True):
                self.assertEqual(icono_tema.archivo_actual().name, "kuruf-negra.ico")
            with mock.patch.object(icono_tema, "tema_claro", lambda: False):
                self.assertEqual(icono_tema.archivo_actual().name, "kuruf-blanca.ico")
        with mock.patch.object(icono_tema, "alto_contraste", lambda: True), \
                mock.patch.object(icono_tema, "tema_claro", lambda: True):
            self.assertEqual(icono_tema.archivo_actual().name, "kuruf-blanca.ico")

    def test_lectura_del_tema_real(self):
        self.assertIn(icono_tema.tema_claro(), (True, False, None))
        self.assertIn(icono_tema.alto_contraste(), (True, False))
        self.assertGreaterEqual(icono_tema.tamano_bandeja(), 16)

    def test_archivos_de_iconos(self):
        carpeta = PROYECTO / "iconos"
        for nombre in ("kuruf-negra.png", "kuruf-blanca.png", "LICENCIA.txt",
                       *(f"kuruf-{t}.png" for t in (16, 24, 32, 48, 64, 128, 256))):
            with self.subTest(nombre=nombre):
                self.assertTrue((carpeta / nombre).exists())
        self.assertTrue((carpeta / "kuruf-256.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn("CC0", (carpeta / "LICENCIA.txt").read_text(encoding="utf-8"))

    def test_ico_con_todos_los_tamanos(self):
        datos = (PROYECTO / "iconos" / "kuruf.ico").read_bytes()
        reservado, tipo, cantidad = struct.unpack("<HHH", datos[:6])
        self.assertEqual((reservado, tipo), (0, 1))
        lados = sorted((datos[6 + 16 * i] or 256) for i in range(cantidad))
        self.assertEqual(lados, [16, 20, 24, 32, 48, 64, 128, 256])

    def test_crear_iconos_es_reproducible(self):
        sys.path.insert(0, str(PROYECTO / "herramientas"))
        try:
            import crear_iconos
        finally:
            sys.path.pop(0)
        carpeta = crear_iconos.crear(Path(tempfile.mkdtemp()) / "iconos")
        self.assertEqual((carpeta / "kuruf.ico").read_bytes(),
                         (PROYECTO / "iconos" / "kuruf.ico").read_bytes())
        # La K negra: el centro del palo es negro y opaco; una esquina es transparente.
        rgba = crear_iconos.imagen(64, crear_iconos.NEGRO)
        self.assertEqual(tuple(rgba[32, 18]), (0, 0, 0, 255))
        self.assertEqual(rgba[1, 62, 3], 0)
        # Con borde: alrededor de la K hay blanco.
        con_borde = crear_iconos.imagen(64, crear_iconos.NEGRO, crear_iconos.BLANCO)
        self.assertEqual(tuple(con_borde[32, 9][:3]), (255, 255, 255))

    def test_bandeja_carga_el_icono(self):
        import wx

        from asistente.bandeja import crear_icono

        app = wx.App.Get() or wx.App()  # noqa: F841
        for nombre in ("kuruf-negra.ico", "kuruf-blanca.ico", "kuruf.ico"):
            with self.subTest(nombre=nombre):
                self.assertTrue(crear_icono(PROYECTO / "iconos" / nombre).IsOk())
        self.assertTrue(crear_icono(PROYECTO / "iconos" / "no-existe.ico").IsOk())  # respaldo dibujado


class PruebaComoTeLlamas(unittest.TestCase):
    def test_frases_en_espanol(self):
        e = Entendedor(PROYECTO / "ordenes.ini")
        for frase in ("cómo te llamas", "como te llamas", "quién eres", "cuál es tu nombre"):
            with self.subTest(frase=frase):
                self.assertEqual(e.entender(frase).orden.accion, "nombre")

    def test_frases_en_ingles(self):
        e = Entendedor(PROYECTO / "ordenes_en.ini")
        for frase in ("what is your name", "who are you"):
            with self.subTest(frase=frase):
                self.assertEqual(e.entender(frase).orden.accion, "nombre")

    def test_respuesta(self):
        n = nuevo_nucleo()
        n.voz.dichos.clear()
        n.procesar_escrito("cómo te llamas")
        self.assertEqual(n.voz.dichos[-1], FRASE_NOMBRE)
        n.procesar_escrito("quién eres")
        self.assertEqual(n.voz.dichos[-1], FRASE_NOMBRE)

    def test_cierra_kuruf(self):
        e = Entendedor(PROYECTO / "ordenes.ini")
        self.assertEqual(e.entender("cierra kuruf").orden.accion, "salir")
        self.assertEqual(e.entender("cierra el asistente").orden.accion, "salir")  # sigue funcionando


if __name__ == "__main__":
    unittest.main()
