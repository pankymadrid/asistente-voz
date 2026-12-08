# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de la versión 0.2.7 (version-0.2.7.md): desinstalar nunca borra los datos
personales sin que la persona lo elija, y el instalador de Linux habla o pita.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import VERSION  # noqa: E402
from asistente.configuracion import PROYECTO  # noqa: E402

sys.path.insert(0, str(PROYECTO / "empaquetar"))
import construir_deb  # noqa: E402

ISS = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")


def procedimiento(nombre):
    inicio = ISS.index(f"procedure {nombre}")
    return ISS[inicio:ISS.index("\nend;", inicio)]


class PruebaVersion(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 7))  # 0.2.8: la versión sube
        self.assertTrue((PROYECTO / "version-0.2.7.md").exists())


class PruebaDesinstaladorWindows(unittest.TestCase):
    def test_en_silencio_sale_antes_de_preguntar_o_borrar(self):
        codigo = procedimiento("CurUninstallStepChanged")
        silencio = codigo.index("if UninstallSilent then\n    exit;")
        self.assertLess(silencio, codigo.index("MsgBox("))
        self.assertLess(silencio, codigo.index("DelTree("))

    def test_solo_borra_si_la_respuesta_es_si_y_empieza_en_no(self):
        codigo = procedimiento("CurUninstallStepChanged")
        self.assertEqual(codigo.count("DelTree("), 1)
        self.assertRegex(codigo, r"MsgBox\(Msg\('BorrarDatos'\), mbConfirmation, MB_YESNO or MB_DEFBUTTON2\) "
                                 r"= IDYES then\s+DelTree\(Datos")
        self.assertNotIn("SuppressibleMsgBox", codigo)

    def test_la_pregunta_se_dice_en_voz_alta(self):
        codigo = procedimiento("CurUninstallStepChanged")
        self.assertIn("DecirConSapi(Msg('BorrarDatos') + ' ' + Msg('TeclasConservar')", codigo)
        self.assertIn("es.TeclasConservar=Para conservar tus datos, aprieta Enter", ISS)
        self.assertIn("en.TeclasConservar=", ISS)

    def test_no_borra_la_carpeta_vieja_ni_otras(self):
        self.assertEqual(ISS.count("DelTree("), 1)
        self.assertNotIn("AsistenteVoz')", procedimiento("CurUninstallStepChanged").split("DelTree")[0]
                         .split("Datos :=")[-1])


class PruebaInstalacionSilenciosa(unittest.TestCase):
    def test_no_queda_esperando_la_casilla_de_la_licencia(self):
        inicio = ISS.index("function NextButtonClick")
        codigo = ISS[inicio:ISS.index("\nend;", inicio)]
        silencio = codigo.index("if WizardSilent then\n    exit;")
        self.assertLess(silencio, codigo.index("FaltaLicencia"))
        self.assertLess(silencio, codigo.index("AbrirNvda"))


class PruebaPortable(unittest.TestCase):
    def setUp(self):
        from test_version_024 import app_wx

        app_wx()
        from asistente import ventanas_herramientas

        self.vh = ventanas_herramientas

    def test_no_borra_si_se_dice_no(self):
        from test_version_024 import config_nueva

        respuestas = iter([True, False])  # sí a desinstalar, no a borrar los datos
        with mock.patch.object(self.vh, "preguntar_seguro", side_effect=lambda *a, **k: next(respuestas)), \
                mock.patch.object(self.vh.cfg, "es_portable", return_value=True), \
                mock.patch.object(self.vh, "borrar_datos_personales") as borrar:
            self.assertFalse(self.vh.desinstalar(None, config_nueva(), None, lambda m: None))
        borrar.assert_not_called()

    def test_la_pregunta_de_borrar_empieza_en_no(self):
        from test_version_024 import config_nueva

        d = self.vh.PreguntaSegura(None, "¿Borro tus datos?", "Desinstalar", "&Sí", "&No", config_nueva())
        try:
            self.assertIs(d.FindFocus(), d.no)
            self.assertEqual(d.GetEscapeId(), self.vh.wx.ID_NO)
        finally:
            d.Destroy()


class PruebaDebian(unittest.TestCase):
    def test_no_toca_la_carpeta_personal(self):
        texto = (PROYECTO / "empaquetar" / "construir_deb.py").read_text(encoding="utf-8")
        self.assertNotIn('"postrm"', texto)
        self.assertNotIn(".config", construir_deb.PRERM)
        self.assertNotIn("rm -rf ~", construir_deb.PRERM)
        self.assertNotIn("$HOME", construir_deb.PRERM)

    def test_leeme_explica_desinstalar(self):
        leeme = construir_deb.LEEME.format(v=VERSION)
        self.assertIn("sudo apt remove kuruf", leeme)
        self.assertIn("~/.config/kuruf", leeme)
        self.assertIn('"apt purge" los borran', leeme)


class PruebaInstaladorLinux(unittest.TestCase):
    def test_textos_de_ayuda(self):
        comando = "bash /media/*/*/instalar-asistente.sh"
        leeme = construir_deb.LEEME.format(v=VERSION)
        self.assertIn("Control + Alt + T", leeme)
        self.assertIn(comando, leeme)
        self.assertIn('bash "$(find /media -name instalar-asistente.sh | head -n 1)"', leeme)
        self.assertIn(comando, construir_deb.INSTALAR_DESKTOP)
        self.assertTrue(construir_deb.INSTALAR_DESKTOP.splitlines()[0].startswith("#"))
        self.assertIn("[Desktop Entry]", construir_deb.INSTALAR_DESKTOP)

    def test_orden_de_voces_y_pitidos(self):
        sh = construir_deb.INSTALAR_SH
        self.assertIn("for voz in spd-say espeak-ng espeak; do", sh)
        self.assertIn("pitidos", sh)
        self.assertIn('REGISTRO="${HOME:-/tmp}/kuruf-instalador.log"', sh)
        self.assertNotIn("\r", sh)

    @unittest.skipUnless(shutil.which("bash"), "hace falta bash")
    def test_sin_voces_pita_y_anota(self):
        """Corre el instalador de verdad, sin .deb y sin voces, en una carpeta con espacios."""
        raiz = Path(tempfile.mkdtemp())
        carpeta = raiz / "pendrive con espacios" / "Kuruf para probar"
        carpeta.mkdir(parents=True)
        (carpeta / "instalar-asistente.sh").write_bytes(construir_deb.INSTALAR_SH.encode("utf-8"))
        casa = raiz / "casa"
        casa.mkdir()
        bash = shutil.which("bash")
        r = subprocess.run([bash, "-c", 'HOME="$1" PATH=/usr/bin:/bin bash "$2"/*/*/instalar-asistente.sh',
                            "prueba", casa.as_posix(), raiz.as_posix()],
                           input=b"\n", capture_output=True, timeout=60)
        salida = r.stdout.decode("utf-8", "replace")
        self.assertEqual(r.returncode, 1)
        self.assertIn("No encontré ninguna voz", salida)
        self.assertIn("\a", salida)
        self.assertIn("No encontré el paquete", salida)
        registro = (casa / "kuruf-instalador.log").read_text(encoding="utf-8")
        self.assertIn("No funciona ninguna voz", registro)
        self.assertIn("Fin, código 1", registro)


class PruebaDocumentos(unittest.TestCase):
    def test_leeme_y_version(self):
        texto = (PROYECTO / "version-0.2.7.md").read_text(encoding="utf-8")
        self.assertIn("UninstallSilent", texto)
        self.assertIn("bash /media/*/*/instalar-asistente.sh", texto)
        self.assertTrue(re.search(r"0\.2\.7", (PROYECTO / "LEEME.md").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
