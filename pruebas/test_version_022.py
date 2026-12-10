# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.2: lectura propia (título, selección,
lo copiado, dónde estoy), Orca en Linux, instalador que habla y carpeta para
pendrive de Linux.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import VERSION, lectores, lectura  # noqa: E402
from asistente.configuracion import PROYECTO  # noqa: E402

EN_WINDOWS = sys.platform == "win32"


class PruebaOrdenesDeLectura(unittest.TestCase):
    def setUp(self):
        self.n = nuevo_nucleo()

    def accion(self, frase):
        i = self.n.entendedor.entender(frase)
        self.assertIsNotNone(i, frase)
        return i.orden.accion

    def test_frases(self):
        self.assertEqual(self.accion("lee el título"), "titulo")
        self.assertEqual(self.accion("lee la selección"), "seleccion")
        self.assertEqual(self.accion("lee lo seleccionado"), "seleccion")
        self.assertEqual(self.accion("lee lo copiado"), "portapapeles")
        self.assertEqual(self.accion("lee el portapapeles"), "portapapeles")
        self.assertEqual(self.accion("dónde estoy"), "donde")
        self.assertEqual(self.accion("en qué programa estoy"), "donde")

    def dice(self, frase):
        self.n.voz.dichos.clear()
        self.n.procesar_texto(frase)
        return " ".join(self.n.voz.dichos)

    def test_donde_estoy(self):
        with mock.patch.object(lectura, "donde", return_value=("Bloc de notas", "nota.txt: Bloc de notas")):
            self.assertIn("Estás en Bloc de notas, ventana: nota.txt: Bloc de notas", self.dice("dónde estoy"))
        with mock.patch.object(lectura, "donde", return_value=("Explorador", "Explorador")):
            self.assertEqual(self.dice("dónde estoy"), "Estás en Explorador.")
        with mock.patch.object(lectura, "donde", return_value=(None, None)):
            self.assertIn("No sé", self.dice("dónde estoy"))

    def test_lee_lo_copiado_y_el_titulo(self):
        with mock.patch.object(lectura, "portapapeles", return_value="hola mundo"):
            self.assertEqual(self.dice("lee lo copiado"), "hola mundo")
        with mock.patch.object(lectura, "portapapeles", return_value="  "):
            self.assertIn("No hay texto copiado", self.dice("lee lo copiado"))
        with mock.patch.object(lectura, "titulo", return_value="Documento - Word"):
            self.assertEqual(self.dice("lee el título"), "Documento - Word")

    def test_seleccion(self):
        # En modo simulación no se aprieta Control + C.
        self.assertIn("modo de prueba", self.dice("lee la selección"))
        self.assertIn(("seleccion", ""), self.n.acciones.anotado)
        self.n.acciones.simular = False
        try:
            with mock.patch.object(lectura, "seleccion", return_value="texto marcado"):
                self.assertEqual(self.dice("lee la selección"), "texto marcado")
            with mock.patch.object(lectura, "seleccion", return_value=None):
                self.assertIn("No hay texto marcado", self.dice("lee la selección"))
            with mock.patch.object(lectura, "seleccion", side_effect=lectura.EnConsola()):
                self.assertIn("consola", self.dice("lee la selección"))
        finally:
            self.n.acciones.simular = True

    def test_ayuda_nombra_las_nuevas(self):
        ayuda = self.dice("ayuda")
        for orden in ("lee la selección", "lee lo copiado", "dónde estoy", "lee el título"):
            self.assertIn(orden, ayuda)


@unittest.skipUnless(EN_WINDOWS, "solo en Windows")
class PruebaLecturaWindows(unittest.TestCase):
    def test_ventana_activa_y_programa(self):
        programa, titulo = lectura.donde()
        self.assertIsInstance(titulo, str)
        self.assertEqual(lectura.titulo(), titulo)
        self.assertEqual(lectura.nombre_programa(sys.executable).lower().startswith("python"), True)

    def test_portapapeles_se_guarda_y_se_devuelve(self):
        import win32clipboard

        antes = lectura.guardar_portapapeles()
        try:
            lectura.restaurar_portapapeles({13: "prueba ñandú".encode("utf-16-le") + b"\0\0"})
            self.assertEqual(lectura.portapapeles(), "prueba ñandú")
            copia = lectura.guardar_portapapeles()
            self.assertIn(win32clipboard.CF_UNICODETEXT, copia)
            lectura.restaurar_portapapeles({})
            self.assertIsNone(lectura.portapapeles())
            lectura.restaurar_portapapeles(copia)
            self.assertEqual(lectura.portapapeles(), "prueba ñandú")
        finally:
            lectura.restaurar_portapapeles(antes)  # deja el portapapeles como estaba

    def test_consolas_no_reciben_control_c(self):
        with mock.patch.object(lectura, "_clase_ventana", return_value="ConsoleWindowClass"), \
                mock.patch.object(lectura, "_apretar_control_c") as apretar:
            with self.assertRaises(lectura.EnConsola):
                lectura.seleccion()
            apretar.assert_not_called()


class PruebaLectores(unittest.TestCase):
    def test_lector_activo_no_revienta(self):
        self.assertIn(lectores.lector_activo(), (True, False))

    def test_orca_solo_en_linux_y_sin_lector(self):
        with mock.patch.object(lectores.sys, "platform", "linux"), \
                mock.patch.object(lectores.shutil, "which", return_value="/usr/bin/orca"), \
                mock.patch.object(lectores, "lector_activo", return_value=False):
            self.assertTrue(lectores.debe_ofrecer_orca())
        with mock.patch.object(lectores.sys, "platform", "linux"), \
                mock.patch.object(lectores.shutil, "which", return_value="/usr/bin/orca"), \
                mock.patch.object(lectores, "lector_activo", return_value=True):
            self.assertFalse(lectores.debe_ofrecer_orca())
        with mock.patch.object(lectores.sys, "platform", "win32"):
            self.assertFalse(lectores.debe_ofrecer_orca())

    def test_activar_orca(self):
        llamadas = []
        with mock.patch.object(lectores.shutil, "which", return_value="/usr/bin/x"), \
                mock.patch.object(lectores, "_correr", side_effect=lambda a, *r: llamadas.append(a)), \
                mock.patch.object(lectores, "orca_funcionando", return_value=False), \
                mock.patch.object(lectores.subprocess, "Popen") as popen:
            self.assertTrue(lectores.activar_orca())
        self.assertIn(["gsettings", "set", "org.gnome.desktop.a11y.applications",
                       "screen-reader-enabled", "true"], llamadas)
        self.assertEqual(popen.call_args[0][0], ["orca", "--replace"])


class PruebaEmpaquetado022(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PROYECTO / "empaquetar"))

    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 2))  # 0.2.10: se compara como números

    def test_instalador_habla(self):
        iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")
        for texto in ("SAPI.SpVoice", "nvdaController_speakText", "nvdaController_testIfRunning",
                      "FreedomSci.JawsApi", "Narrator.exe", "TECLA_F5", "&Repetir (F5)",
                      "Este computador no tiene lector de pantalla", "Instalar NVDA",
                      "Activar el &Narrador", "Seguir sin lector", "KeyPreview",
                      "Windows más T, luego Fin, luego Enter y luego Alt más S"):
            self.assertIn(texto, iss)
        # Lo que se muestra durante la instalación va antes del programa (compresión sólida).
        self.assertLess(iss.index('Source: "{#Textos}'), iss.index('Source: "{#Fuente}'))
        self.assertLess(iss.index("nvdaControllerClient.dll\"; Flags: dontcopy"), iss.index('Source: "{#Fuente}'))

    def test_deb_recomienda_orca_y_xclip(self):
        import construir_deb as c

        self.assertIn("orca", c.RECOMIENDA)
        self.assertTrue(any("xclip" in r for r in c.RECOMIENDA))
        self.assertIn("speech-dispatcher", c.DEPENDENCIAS)

    def test_carpeta_pendrive(self):
        import construir_deb as c

        with tempfile.TemporaryDirectory() as d:
            salida = Path(d)
            deb = salida / f"kuruf_{VERSION}-1_amd64.deb"
            deb.write_bytes(b"!<arch>\n")
            carpeta = c.armar_pendrive(deb, salida)
            nombres = sorted(p.name for p in carpeta.iterdir())
            self.assertEqual(nombres, sorted([deb.name, "instalar-asistente.sh",
                                              "instalar-asistente.desktop", "LEEME.txt"]))
            sh = (carpeta / "instalar-asistente.sh").read_bytes()
            self.assertNotIn(b"\r\n", sh)  # saltos de línea de Linux
            self.assertTrue(sh.startswith(b"#!/bin/sh"))
            texto = sh.decode("utf-8")
            for parte in ("spd-say", "espeak-ng", "pkexec", "pgrep -x orca", "orca --replace"):
                self.assertIn(parte, texto)
            leeme = (carpeta / "LEEME.txt").read_text(encoding="utf-8")
            self.assertIn(f"sudo apt install ./kuruf_{VERSION}-1_amd64.deb", leeme)
            escritorio = (carpeta / "instalar-asistente.desktop").read_text(encoding="utf-8")
            self.assertIn("Terminal=true", escritorio)
            self.assertIn("instalar-asistente.sh", escritorio)


if __name__ == "__main__":
    unittest.main()
