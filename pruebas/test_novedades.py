# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.1: firma Ed25519, códigos de
agradecimiento, donaciones, primer inicio, permiso con contraseña, micrófono,
colores, ventanas nuevas y paquete .deb.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import datetime
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_asistente import DATOS, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import colores, donaciones, ed25519, microfono  # noqa: E402
from asistente.configuracion import PROYECTO, Configuracion, enlace  # noqa: E402

PRIVADA_PRUEBA = bytes(range(32))
PUBLICA_PRUEBA = ed25519.clave_publica(PRIVADA_PRUEBA)


def nueva_config(nombre):
    return Configuracion(Path(DATOS) / f"{nombre}.ini")


class PruebaEd25519(unittest.TestCase):
    def test_vectores_rfc8032(self):
        casos = [
            ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
             "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", b"",
             "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
             "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
            ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
             "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", b"\x72",
             "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
             "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
        ]
        for privada, publica, mensaje, firma in casos:
            privada, publica, firma = bytes.fromhex(privada), bytes.fromhex(publica), bytes.fromhex(firma)
            self.assertEqual(ed25519.clave_publica(privada), publica)
            self.assertEqual(ed25519.firmar(privada, mensaje), firma)
            self.assertTrue(ed25519.verificar(publica, mensaje, firma))
            self.assertFalse(ed25519.verificar(publica, mensaje + b"x", firma))
            mala = bytearray(firma)
            mala[10] ^= 1
            self.assertFalse(ed25519.verificar(publica, mensaje, bytes(mala)))

    def test_datos_malos_no_revientan(self):
        self.assertFalse(ed25519.verificar(b"corta", b"", b"x" * 64))
        self.assertFalse(ed25519.verificar(PUBLICA_PRUEBA, b"", b"\xff" * 64))


class PruebaCodigos(unittest.TestCase):
    def test_crear_y_leer(self):
        fecha = datetime.date(2026, 12, 6)
        codigo = donaciones.crear_codigo(PRIVADA_PRUEBA, "E", fecha, b"\x01\x02\x03\x04")
        self.assertTrue(codigo.startswith("ASV-"))
        info = donaciones.leer_codigo(codigo, PUBLICA_PRUEBA)
        self.assertEqual(info, {"tipo": "E", "fecha": fecha, "id": "01020304"})
        # Se acepta en minúsculas, con espacios en vez de guiones.
        self.assertEqual(donaciones.leer_codigo(codigo.lower().replace("-", " "), PUBLICA_PRUEBA), info)

    def test_codigo_alterado_o_de_otra_clave(self):
        codigo = donaciones.crear_codigo(PRIVADA_PRUEBA, "D")
        cambiado = codigo[:10] + ("A" if codigo[10] != "A" else "B") + codigo[11:]
        self.assertIsNone(donaciones.leer_codigo(cambiado, PUBLICA_PRUEBA))
        self.assertIsNone(donaciones.leer_codigo(codigo))  # la clave pública real es otra
        for malo in ("", "hola", "ASV-123", "ASV-" + "A" * 116):
            self.assertIsNone(donaciones.leer_codigo(malo, PUBLICA_PRUEBA), malo)

    def test_clave_publica_del_programa(self):
        self.assertEqual(len(donaciones.CLAVE_PUBLICA), 32)
        self.assertNotEqual(donaciones.CLAVE_PUBLICA, bytes(32))

    def test_clave_privada_fuera_de_git(self):
        r = subprocess.run(["git", "check-ignore", "-q", "claves-privadas/clave-privada-ed25519.txt"],
                           cwd=PROYECTO)
        self.assertEqual(r.returncode, 0, "claves-privadas debe estar en .gitignore")

    def test_opcion_verificar_codigo(self):
        codigo = donaciones.crear_codigo(PRIVADA_PRUEBA, "D")
        base = [sys.executable, "-m", "asistente", "--verificar-codigo"]
        self.assertEqual(subprocess.run(base + ["ASV-NOVALE"], cwd=PROYECTO).returncode, 2)
        # Firmado con la clave de prueba: no vale para el programa real.
        self.assertEqual(subprocess.run(base + [codigo], cwd=PROYECTO).returncode, 2)


class PruebaDonaciones(unittest.TestCase):
    def setUp(self):
        self.c = nueva_config(f"donaciones-{self.id()}")
        self.d = donaciones.Donaciones(self.c, PUBLICA_PRUEBA)
        self.inicio = datetime.date(2026, 12, 6)

    def dia(self, n):
        return self.inicio + datetime.timedelta(days=n)

    def test_una_vez_al_mes(self):
        self.assertIsNone(self.d.que_mostrar(self.dia(0)))  # primer inicio: anota la fecha
        self.assertEqual(self.c.get("donaciones", "instalado"), "2026-12-06")
        self.assertIsNone(self.d.que_mostrar(self.dia(29)))
        self.assertEqual(self.d.que_mostrar(self.dia(30)), "pedir")
        self.d.mostrado("pedir", self.dia(30))  # "Recordarme el próximo mes"
        self.assertIsNone(self.d.que_mostrar(self.dia(45)))
        self.assertEqual(self.d.que_mostrar(self.dia(60)), "pedir")

    def test_ya_done_apaga_y_agradece_cada_anio(self):
        self.d.que_mostrar(self.dia(0))
        self.d.ya_done()
        self.assertIsNone(self.d.que_mostrar(self.dia(40)))
        self.assertIsNone(self.d.que_mostrar(self.dia(364)))
        un_anio = datetime.date(2027, 12, 6)
        self.assertEqual(self.d.que_mostrar(un_anio), "agradecer")
        self.d.mostrado("agradecer", un_anio)
        self.assertIsNone(self.d.que_mostrar(un_anio + datetime.timedelta(days=100)))
        self.assertEqual(self.d.que_mostrar(datetime.date(2028, 12, 6)), "agradecer")

    def test_codigo_apaga_la_ventana(self):
        self.d.que_mostrar(self.dia(0))
        self.assertIsNone(self.d.usar_codigo("ASV-MALO"))
        self.assertFalse(self.d.ya_dono)
        codigo = donaciones.crear_codigo(PRIVADA_PRUEBA, "P")
        self.assertEqual(self.d.usar_codigo(codigo)["tipo"], "P")
        self.assertTrue(self.d.ya_dono)
        self.assertIsNone(self.d.que_mostrar(self.dia(30)))

    def test_codigo_del_instalador(self):
        carpeta = Path(tempfile.mkdtemp(prefix="codigo-instalador-"))
        archivo = carpeta / donaciones.ARCHIVO_CODIGO_INSTALADOR
        archivo.write_text(donaciones.crear_codigo(PRIVADA_PRUEBA, "D"), encoding="utf-8")
        self.assertIsNotNone(self.d.revisar_codigo_instalador(carpeta))
        self.assertFalse(archivo.exists())
        self.assertTrue(self.d.ya_dono)
        self.assertIsNone(self.d.revisar_codigo_instalador(carpeta))

    def test_texto_de_agradecimiento(self):
        self.assertIn("Sin donativos como el tuyo, no podría existir", donaciones.TEXTO_AGRADECER)
        self.assertIn("nunca se bloquea", donaciones.TEXTO_PEDIR)

    def test_direccion_en_un_solo_lugar(self):
        self.assertEqual(enlace("donaciones"), "")  # todavía no existe la página
        self.assertEqual(enlace("no_existe"), "")


class PruebaPerfilYPermisos(unittest.TestCase):
    def test_saludo_con_nombre_solo_si_es_personal(self):
        n = nuevo_nucleo({("perfil", "tipo_equipo"): "personal", ("perfil", "nombre"): "Punky",
                          ("general", "saludo"): False})  # sin el saludo de la 0.2.3
        n.manejar("listo")
        self.assertEqual(n.voz.dichos[-1], "Kuruf listo, Punky.")
        n = nuevo_nucleo({("perfil", "tipo_equipo"): "compartido", ("perfil", "nombre"): "Punky",
                          ("general", "saludo"): False})
        n.manejar("listo")
        self.assertEqual(n.voz.dichos[-1], "Kuruf listo.")

    def test_permiso_cancelado_no_abre(self):
        n = nuevo_nucleo()
        n.respuesta_permiso = "cancelado"
        n.procesar_texto("abre documentos")
        self.assertEqual(n.acciones.anotado, [])
        self.assertEqual(n.voz.dichos[-1], "No se dio el permiso.")
        self.assertFalse(n.config.get("carpetas", "personales_autorizadas"))

    def test_permiso_incorrecto_no_abre(self):
        n = nuevo_nucleo()
        n.respuesta_permiso = "incorrecta"
        n.procesar_texto("abre documentos")
        self.assertEqual(n.acciones.anotado, [])
        self.assertIn("No se dio el permiso", n.voz.dichos[-1])

    def test_cuenta_sin_contrasena_confirma_con_tecla(self):
        n = nuevo_nucleo()
        n.respuesta_permiso = "sin_contrasena"
        n.procesar_texto("abre documentos")
        self.assertIn("Control derecho más Enter", n.voz.dichos[-1])
        self.assertEqual(n.acciones.anotado, [])
        n.confirmar()
        self.assertEqual(n.acciones.anotado[-1][0], "abrir")
        self.assertTrue(n.config.get("carpetas", "personales_autorizadas"))

    def test_nunca_registra_la_contrasena(self):
        texto = (PROYECTO / "asistente" / "permiso_sistema.py").read_text(encoding="utf-8")
        self.assertNotIn("clave.value", texto)  # la contraseña nunca se vuelve texto de Python


class PruebaMicrofonoYColores(unittest.TestCase):
    def test_clasificar_nivel(self):
        self.assertEqual(microfono.clasificar(0.0), "nada")
        self.assertEqual(microfono.clasificar(0.02), "bajo")
        self.assertEqual(microfono.clasificar(0.4), "bien")
        self.assertEqual(microfono.FRASES["bien"], "Te escucho bien.")
        self.assertTrue(microfono.FRASES["bajo"].startswith("Te escucho muy bajo"))
        self.assertEqual(microfono.FRASES["nada"], "No llega sonido de este micrófono.")

    def test_colores(self):
        self.assertEqual(colores.modo_efectivo("oscuro"), "oscuro")
        self.assertEqual(colores.modo_efectivo("alto_contraste"), "alto_contraste")
        self.assertIsNone(colores.modo_efectivo("normal"))
        self.assertIn(colores.modo_efectivo("sistema"), (None, "oscuro"))
        self.assertEqual(colores.PALETAS["oscuro"][1], (255, 255, 255))  # letras blancas


class PruebaVentanasNuevas(unittest.TestCase):
    def test_ventanas(self):
        import wx

        from asistente.ventana_config import VentanaConfiguracion
        from asistente.ventanas_extra import (ConfirmarSinContrasena, OpcionesDonacion, Perfil,
                                              Registro, VentanaDonacion)

        app = wx.App()
        c = nueva_config("ventanas-nuevas")
        c.set("perfil", "nombre", "Punky")
        p = Perfil(None, c, primera_vez=True)
        p.compartido.SetValue(True)
        p.guardar_en(c)
        self.assertEqual(c.get("perfil", "tipo_equipo"), "compartido")
        self.assertEqual(c.get("perfil", "nombre"), "")  # compartido: no guarda datos personales
        p.Destroy()
        p = Perfil(None, c)
        p.personal.SetValue(True)
        p.nombre.SetValue("  Panky ")
        p.guardar_en(c)
        self.assertEqual(c.get("perfil", "nombre"), "Panky")
        p.Destroy()

        d = donaciones.Donaciones(c, PUBLICA_PRUEBA)
        for que, esperados in (("pedir", ["Donar", "Ya doné", "Recordarme el próximo mes"]),
                               ("agradecer", ["Donar de nuevo", "Ahora no"])):
            v = VentanaDonacion(None, d, que)
            etiquetas = [h.GetLabel().replace("&", "") for h in v.GetChildren()[0].GetChildren()]
            for e in esperados:
                self.assertIn(e, etiquetas, que)
            v.Destroy()

        r = Registro(None, c)
        r.nombre.SetValue("Punky")
        r.uso.SetSelection(r.uso.valores.index("empresa"))
        r._cambio(None)
        self.assertTrue(r.plan.IsShown())
        r.guardar_en(c)
        self.assertEqual(c.get("registro", "uso"), "empresa")
        r.Destroy()
        OpcionesDonacion(None, d).Destroy()
        ConfirmarSinContrasena(None, "Prueba.").Destroy()

        v = VentanaConfiguracion(None, c)
        self.assertIn("", v.mics)  # micrófono predeterminado
        v.colores.SetSelection(v.colores.valores.index("oscuro"))
        v.guardar_en(c)
        self.assertEqual(c.get("general", "colores"), "oscuro")
        v.Destroy()
        v = VentanaConfiguracion(None, c)  # se abre con la paleta oscura
        self.assertEqual(v.panel.GetBackgroundColour().Get(False), (30, 30, 30))
        v.Destroy()
        app.Destroy()


class PruebaEmpaquetado(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PROYECTO / "empaquetar"))

    def test_formato_deb(self):
        import io
        import tarfile

        import construir_deb as c

        p = c.Paquete()
        p.agregar("usr/bin/kuruf", c.LANZADOR % "", 0o755)
        p.agregar("opt/kuruf/a.txt", "á")
        deb = c.ar([("debian-binary", b"2.0\n"), ("data.tar.xz", p.tar("xz"))])
        miembros = c.leer_ar(deb)
        self.assertEqual([n for n, _ in miembros], ["debian-binary", "data.tar.xz"])
        t = tarfile.open(fileobj=io.BytesIO(miembros[1][1]))
        info = t.getmember("./usr/bin/kuruf")
        self.assertEqual(info.mode, 0o755)
        self.assertEqual(info.uid, 0)
        self.assertIn("./opt/kuruf", t.getnames())  # también las carpetas

    def test_deb_no_lleva_cosas_de_windows_ni_la_clave(self):
        import construir_deb as c

        for prohibido in (".dll", ".exe", "claves-privadas", "clave-privada"):
            self.assertIn(prohibido, c.NO_INCLUIR)
        self.assertIn("speech-dispatcher", c.DEPENDENCIAS)
        self.assertTrue(any("pkexec" in d for d in c.DEPENDENCIAS))

    def test_texto_rtf_del_instalador(self):
        import construir_windows as w

        rtf = w.a_rtf("Licencia: sí {ñ}\\\n")
        rtf.encode("ascii")  # solo ASCII
        self.assertIn("s\\u237?", rtf)
        self.assertIn("\\{\\u241?\\}", rtf)
        self.assertIn("\\par", rtf)

    def test_instalador_tiene_los_pasos(self):
        iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8")
        for texto in ("Acepto la licencia", "Acepto los &permisos", "Guardar una copia en Documentos",
                      "PrivilegesRequired=lowest", "escritorio", "menuinicio", "Anclar a la barra de tareas",
                      "Hacer un &donativo", "Abrir Kuruf y el tutorial ahora",  # 0.2.4 (Kuruf desde 0.2.5)
                      "borrar también tus datos personales",
                      "Código de agradecimiento"):
            self.assertIn(texto, iss)

    def test_receta_saca_asio(self):
        spec = (PROYECTO / "empaquetar" / "asistente.spec").read_text(encoding="utf-8")
        self.assertIn("-asio", spec)
        self.assertIn("claves-privadas", spec)


class PruebaLinux(unittest.TestCase):
    def test_traducir_teclas_x11(self):
        from asistente.teclado_linux import OTRA_TECLA, traducir

        self.assertEqual(traducir("Control_R", 105), 0xA3)
        self.assertEqual(traducir("Return", 36), 0x0D)
        # Desde 0.2.3 las letras tienen su código (sirven para los atajos); siguen siendo "otra tecla".
        self.assertEqual(traducir("c", 54), ord("C"))
        self.assertEqual(traducir("semicolon", 47), OTRA_TECLA + 47)


if __name__ == "__main__":
    unittest.main()
