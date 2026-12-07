# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas automáticas sin micrófono.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

DATOS = tempfile.mkdtemp(prefix="asistente-prueba-")
os.environ["ASISTENTE_DATOS"] = DATOS
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from asistente import inicio_automatico  # noqa: E402
from asistente.actuar import carpeta_windows  # noqa: E402
from asistente.configuracion import Configuracion  # noqa: E402
from asistente.entender import Entendedor  # noqa: E402
from asistente.nucleo import Nucleo  # noqa: E402
from asistente.sonidos import NOTAS, Sonidos  # noqa: E402
from asistente.teclado import VK_ESCAPE, VK_Q, VK_RETURN, Detector  # noqa: E402

RCTRL = 0xA3
LSHIFT = 0xA0
VK_C = 0x43


class VozFalsa:
    def __init__(self):
        self.dichos = []
        self.ultimo = ""
        self.callada = 0

    def decir(self, texto, recordar=True):
        self.dichos.append(texto)
        if recordar:
            self.ultimo = texto

    def callar(self):
        self.callada += 1

    def esperar(self, maximo=3):
        pass

    def aplicar_config(self):
        pass


class SonidosFalsos:
    def __init__(self):
        self.tocados = []

    def tocar(self, nombre, banco=None):
        self.tocados.append(nombre)


class OidoFalso:
    listo = True
    escuchando = False


def nuevo_nucleo(ajustes=None):
    config = Configuracion(Path(DATOS) / f"config-{time.time_ns()}.ini")
    for (seccion, clave), valor in (ajustes or {}).items():
        config.set(seccion, clave, valor)
    entendedor = Entendedor(nombres_usuario=config.nombres)
    n = Nucleo(config, VozFalsa(), SonidosFalsos(), OidoFalso(), entendedor, simular=True)
    # La contraseña del equipo: en las pruebas no se abre la ventana real.
    n.permisos_pedidos = []
    n.respuesta_permiso = "ok"
    n.verificar_identidad = lambda motivo: (n.permisos_pedidos.append(motivo), n.respuesta_permiso)[1]
    n.configuracion_abierta = False
    n.al_abrir_configuracion = lambda: setattr(n, "configuracion_abierta", True)
    return n


class PruebaEntender(unittest.TestCase):
    def setUp(self):
        self.e = Entendedor()

    def orden(self, texto):
        i = self.e.entender(texto)
        return (i.orden.clave, i.parametro) if i else None

    def test_ordenes_simples(self):
        casos = {
            "qué hora es": "hora", "que hora es": "hora", "¿Qué día es hoy?": "dia",
            "lee el portapapeles": "portapapeles", "lee el título": "titulo",
            "batería": "bateria", "cuánta batería queda": "bateria", "repite": "repite",
            "ayuda": "ayuda", "qué puedo decir": "ayuda", "sube el volumen": "subir_volumen",
            "baja el volumen": "bajar_volumen", "más volumen": "subir_volumen",
            "abre configuración": "configuracion", "abre la configuración": "configuracion",
            "salir": "salir", "por favor dime la hora": "hora",
        }
        for texto, clave in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(self.orden(texto)[0], clave)

    def test_abrir_con_nombre(self):
        self.assertEqual(self.orden("abre bloc de notas"), ("abrir", "bloc de notas"))
        self.assertEqual(self.orden("abre el block de notas"), ("abrir", "block de notas"))
        self.assertEqual(self.orden("abre la carpeta de música"), ("abrir", "música"))
        self.assertEqual(self.orden("abre mis documentos"), ("abrir", "documentos"))
        self.assertEqual(self.orden("abre crom"), ("abrir", "crom"))

    def test_escribir_guarda_tildes(self):
        self.assertEqual(self.orden("escribe hola, ¿cómo estás?"), ("escribir", "hola, ¿cómo estás?"))
        # "escribe qué hora es" es un dictado, no la orden de la hora.
        self.assertEqual(self.orden("escribe qué hora es"), ("escribir", "qué hora es"))

    def test_desconocida_y_sugerencia(self):
        self.assertIsNone(self.orden("hola cómo estás"))
        self.assertEqual(self.e.sugerir("que ora es"), "qué hora es")
        self.assertEqual(self.e.sugerir("lee el porta papel"), "lee el portapapeles")
        self.assertIsNone(self.e.sugerir("el perro come pan con mantequilla"))


class PruebaTeclado(unittest.TestCase):
    def test_un_toque_calla(self):
        d = Detector(RCTRL, 450)
        self.assertEqual(d.evento(RCTRL, True, 1000), ([], False))
        self.assertEqual(d.evento(RCTRL, False, 1100), (["callar"], False))

    def test_doble_toque_mantenido_escucha(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        d.evento(RCTRL, False, 1080)
        self.assertEqual(d.evento(RCTRL, True, 1300), (["empezar"], False))
        self.assertEqual(d.evento(RCTRL, True, 1330), ([], False))  # repetición automática
        self.assertEqual(d.evento(RCTRL, False, 4000), (["terminar"], False))

    def test_doble_toque_lento_no_escucha(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        d.evento(RCTRL, False, 1080)
        self.assertEqual(d.evento(RCTRL, True, 1700), ([], False))

    def test_control_c_no_cuenta(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        self.assertEqual(d.evento(VK_C, True, 1050), ([], False))
        d.evento(VK_C, False, 1080)
        self.assertEqual(d.evento(RCTRL, False, 1100), ([], False))
        self.assertEqual(d.evento(RCTRL, True, 1200), ([], False))  # no es doble toque

    def test_otra_tecla_mientras_escucha_aborta(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        d.evento(RCTRL, False, 1050)
        d.evento(RCTRL, True, 1200)
        self.assertEqual(d.evento(VK_C, True, 1500), (["abortar"], False))
        self.assertEqual(d.evento(RCTRL, False, 1600), ([], False))

    def test_enter_y_escape_solo_si_pregunta(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        self.assertEqual(d.evento(VK_RETURN, True, 1050), ([], False))  # pasa normal
        d.evento(VK_RETURN, False, 1060)
        d.evento(RCTRL, False, 1100)
        d.esperando_confirmacion = True
        d.evento(RCTRL, True, 3000)
        self.assertEqual(d.evento(VK_RETURN, True, 3050), (["confirmar"], True))
        self.assertEqual(d.evento(VK_RETURN, True, 3100), ([], True))  # repetición, bloqueada
        self.assertEqual(d.evento(VK_RETURN, False, 3120), ([], True))
        self.assertEqual(d.evento(VK_ESCAPE, True, 3200), (["cancelar"], True))
        self.assertEqual(d.evento(VK_ESCAPE, False, 3220), ([], True))

    def test_cerrar(self):
        d = Detector(RCTRL, 450)
        d.evento(RCTRL, True, 1000)
        d.evento(LSHIFT, True, 1010)
        self.assertEqual(d.evento(VK_Q, True, 1050), (["cerrar"], True))
        self.assertEqual(d.evento(VK_Q, False, 1080), ([], True))

    def test_shift_q_sin_tecla_pasa(self):
        d = Detector(RCTRL, 450)
        d.evento(LSHIFT, True, 1000)
        self.assertEqual(d.evento(VK_Q, True, 1050), ([], False))


class PruebaNucleo(unittest.TestCase):
    def test_hora_responde_sin_sonido(self):
        n = nuevo_nucleo()
        n.procesar_texto("qué hora es")
        self.assertTrue(n.voz.dichos[-1].startswith(("Son las", "Es la")))
        self.assertNotIn("ok", n.sonidos.tocados)

    def test_dia(self):
        n = nuevo_nucleo()
        n.procesar_texto("qué día es")
        self.assertTrue(n.voz.dichos[-1].startswith("Hoy es"))

    def test_titulo_bateria_portapapeles(self):
        n = nuevo_nucleo()
        for orden in ("lee el título", "batería", "lee el portapapeles"):
            n.procesar_texto(orden)
            self.assertNotIn("Ocurrió un error", n.voz.dichos[-1], orden)

    def test_abrir_simple_con_sonido(self):
        n = nuevo_nucleo()
        n.procesar_texto("abre bloc de notas")
        self.assertEqual(n.acciones.anotado[-1], ("abrir", "notepad.exe"))
        self.assertEqual(n.sonidos.tocados[-1], "ok")

    def test_abrir_con_frase(self):
        n = nuevo_nucleo({("ordenes", "confirmacion"): "frase"})
        n.procesar_texto("abre el explorador")
        self.assertEqual(n.voz.dichos[-1], "Abriendo explorador.")

    def test_abrir_carpetas_personales(self):
        n = nuevo_nucleo()
        for nombre, interna in (("documentos", "Documents"), ("escritorio", "Desktop"),
                                ("descargas", "Downloads"), ("música", "Music")):
            n.procesar_texto(f"abre {nombre}")
            self.assertEqual(n.acciones.anotado[-1], ("abrir", carpeta_windows(interna)), nombre)
        # La contraseña se pidió una sola vez, para la primera carpeta personal.
        self.assertEqual(len(n.permisos_pedidos), 1)
        self.assertTrue(n.config.get("carpetas", "personales_autorizadas"))

    def test_abrir_mal_reconocido(self):
        n = nuevo_nucleo()
        n.procesar_texto("abre crom")
        self.assertTrue(n.acciones.anotado[-1][1].endswith("chrome.exe"))

    def test_no_entiende_sugiere_y_confirma(self):
        n = nuevo_nucleo()
        n.procesar_texto("que ora es")
        self.assertIn("¿Quisiste decir: qué hora es?", n.voz.dichos[-1])
        self.assertIn("Control derecho más Enter", n.voz.dichos[-1])
        self.assertTrue(n.pendiente)
        n.confirmar()
        self.assertTrue(n.voz.dichos[-1].startswith(("Son las", "Es la")))
        self.assertIsNone(n.pendiente)

    def test_no_conoce(self):
        n = nuevo_nucleo()
        n.procesar_texto("el perro come pan con mantequilla")
        self.assertEqual(n.voz.dichos[-1], "Escuché: el perro come pan con mantequilla. No conozco esa orden.")

    def test_dictado_pregunta_y_escribe(self):
        n = nuevo_nucleo()
        n.procesar_texto("escribe hola mundo")
        self.assertTrue(n.voz.dichos[-1].startswith("Voy a escribir: hola mundo."))
        self.assertEqual(n.acciones.anotado, [])
        n.confirmar()
        self.assertEqual(n.acciones.anotado[-1], ("escribir", "hola mundo"))
        self.assertEqual(n.voz.dichos[-1], "Escrito.")

    def test_dictado_cancelado(self):
        n = nuevo_nucleo()
        n.procesar_texto("escribe hola mundo")
        n.cancelar()
        self.assertEqual(n.acciones.anotado, [])
        self.assertEqual(n.sonidos.tocados[-1], "cancelar")

    def test_reintentar_reemplaza_pregunta(self):
        n = nuevo_nucleo()
        n.procesar_texto("escribe hola")
        n.procesar_texto("qué hora es")  # volver a hablar encima
        self.assertIsNone(n.pendiente)
        n.confirmar()
        self.assertEqual(n.acciones.anotado, [])

    def test_carpeta_no_permitida_pregunta(self):
        otra = tempfile.mkdtemp(prefix="no-permitida-")
        n = nuevo_nucleo()
        n.config.set_nombres({"mi proyecto": otra})
        n.procesar_texto("abre mi proyecto")
        self.assertIn("no está en tus carpetas permitidas", n.voz.dichos[-1])
        self.assertEqual(n.acciones.anotado, [])
        n.confirmar()
        self.assertEqual(n.acciones.anotado[-1], ("abrir", otra))
        self.assertIn(otra, n.config.get("carpetas", "extra"))
        self.assertEqual(len(n.permisos_pedidos), 1)  # pidió la contraseña antes de agregarla
        n.procesar_texto("abre mi proyecto")  # ahora ya no pregunta
        self.assertEqual(len(n.acciones.anotado), 2)
        self.assertEqual(len(n.permisos_pedidos), 1)

    def test_volumen(self):
        n = nuevo_nucleo()
        n.procesar_texto("sube el volumen")
        n.procesar_texto("baja el volumen")
        self.assertEqual(n.acciones.anotado, [("volumen", "subir"), ("volumen", "bajar")])

    def test_configuracion(self):
        n = nuevo_nucleo()
        n.procesar_texto("abre configuración")
        self.assertEqual(n.acciones.anotado[-1], ("configuracion", ""))

    def test_repite_y_ayuda(self):
        n = nuevo_nucleo()
        n.procesar_texto("qué día es")
        dia = n.voz.dichos[-1]
        n.procesar_texto("repite")
        self.assertEqual(n.voz.dichos[-1], dia)
        n.procesar_texto("repite")
        self.assertEqual(n.voz.dichos[-1], dia)
        n.procesar_texto("qué puedo decir")
        self.assertIn("toca dos veces Control derecho", n.voz.dichos[-1])
        self.assertIn("qué hora es", n.voz.dichos[-1])

    def test_nivel_4_no_permitido(self):
        n = nuevo_nucleo()
        n.entendedor.recargar_si_cambio()
        n.entendedor.ordenes[0].nivel = 4  # la hora, solo para la prueba
        n.procesar_texto("qué hora es")
        self.assertIn("delicada", n.voz.dichos[-1])

    def test_salir(self):
        n = nuevo_nucleo({("general", "despedidas"): False})  # sin las despedidas de la 0.2.3
        n.procesar_texto("salir")
        self.assertEqual(n.voz.dichos[-1], "Hasta luego.")
        self.assertTrue(n.terminado.is_set())

    def test_nada_escuchado(self):
        n = nuevo_nucleo()
        n.procesar_texto("")
        self.assertEqual(n.voz.dichos[-1], "No escuché nada.")


class PruebaConfiguracion(unittest.TestCase):
    def test_guardar_y_leer(self):
        archivo = Path(DATOS) / "config-guardar.ini"
        c = Configuracion(archivo)
        c.set("general", "iniciar_al_encender", True)
        c.set("voz", "velocidad", 4)
        c.set("carpetas", "extra", [r"C:\uno", r"C:\dos"])
        c.set_nombres({"trabajo | oficina": r"C:\trabajo"})
        c.guardar()
        c2 = Configuracion(archivo)
        self.assertTrue(c2.get("general", "iniciar_al_encender"))
        self.assertEqual(c2.get("voz", "velocidad"), 4)
        self.assertEqual(c2.get("carpetas", "extra"), [r"C:\uno", r"C:\dos"])
        self.assertEqual(c2.nombres(), {"trabajo | oficina": r"C:\trabajo"})

    def test_valores_malos_usan_defecto(self):
        archivo = Path(DATOS) / "config-malo.ini"
        archivo.write_text("[voz]\nvelocidad = 99\nmotor = otro\n[teclado]\ntecla = f12\n", encoding="utf-8")
        c = Configuracion(archivo)
        self.assertEqual(c.get("voz", "velocidad"), 0)
        self.assertEqual(c.get("voz", "motor"), "auto")
        self.assertEqual(c.get("teclado", "tecla"), "control_derecho")


class PruebaSonidos(unittest.TestCase):
    def test_genera_sonidos_cortos(self):
        import wave

        s = Sonidos(Configuracion(Path(DATOS) / "config-sonidos.ini"), Path(DATOS) / "sonidos",
                    Path(DATOS) / "chasquidos")
        s.preparar()
        for banco in ("suave", "claro"):
            for nombre in NOTAS:
                with wave.open(str(s.archivo(nombre, banco))) as w:
                    duracion = w.getnframes() / w.getframerate()
                self.assertLess(duracion, 0.2, nombre)
        for cantidad in (1, 2, 3):
            with wave.open(str(s.archivo_chasquidos(cantidad))) as w:
                self.assertLess(w.getnframes() / w.getframerate(), 0.2, cantidad)

    def test_chasquidos_por_defecto(self):
        c = Configuracion(Path(DATOS) / "config-chasquidos.ini")
        s = Sonidos(c, Path(DATOS) / "sonidos", Path(DATOS) / "chasquidos")
        self.assertEqual(c.get("sonidos", "banco"), "chasquidos")
        esperado = {"empezar": 1, "terminar": None, "ok": 1, "importante": 2,
                    "pregunta": 2, "error": 3, "cancelar": 3}
        for aviso, cantidad in esperado.items():
            archivo = s.archivo(aviso)
            self.assertEqual(archivo.name if archivo else None,
                             f"chasquido-{cantidad}.wav" if cantidad else None, aviso)
        c.set("sonidos", "chasquidos_terminar", "1")
        self.assertEqual(s.archivo("terminar").name, "chasquido-1.wav")

    def test_chasquidos_del_proyecto_existen(self):
        from asistente.sonidos import CARPETA_CHASQUIDOS

        for cantidad in (1, 2, 3):
            self.assertTrue((CARPETA_CHASQUIDOS / f"chasquido-{cantidad}.wav").exists())


class PruebaImportanteYSinInternet(unittest.TestCase):
    def test_importante_suena_dos_chasquidos(self):
        n = nuevo_nucleo({("ordenes", "confirmacion"): "sonido"})
        n.procesar_texto("escribe hola")
        self.assertEqual(n.sonidos.tocados[-1], "pregunta")
        n.confirmar()
        self.assertEqual(n.sonidos.tocados[-1], "importante")

    def test_sin_internet_guarda_y_ofrece_a_la_tercera(self):
        n = nuevo_nucleo()
        n.entendedor.recargar_si_cambio()
        hora = next(o for o in n.entendedor.ordenes if o.clave == "hora")
        hora.internet = True  # solo para la prueba: ninguna orden usa internet todavía
        conectado = [False]
        n.hay_internet = lambda: conectado[0]
        n.describir_conexion = lambda: "El modo avión está apagado, el Wi-Fi está desconectado."
        try:
            for vez in (1, 2):
                n.procesar_texto("qué hora es")
                self.assertEqual(n.voz.dichos[-1],
                                 "No hay conexión a internet. Lo haré cuando vuelva la conexión.")
                self.assertIsNone(n.pendiente, f"no debe ofrecer revisar la vez {vez}")
            n.procesar_texto("qué hora es")
            self.assertIn("¿Quieres que revise la conexión del equipo", n.voz.dichos[-1])
            self.assertEqual(len(n.esperando_internet), 1)  # no se guarda repetido
            n.confirmar()
            self.assertEqual(n.voz.dichos[-1], "El modo avión está apagado, el Wi-Fi está desconectado.")
            conectado[0] = True
            n._internet_volvio()
            self.assertTrue(n.voz.dichos[-1].startswith(("Son las", "Es la")))
            self.assertEqual(n.esperando_internet, [])
        finally:
            n.terminado.set()


class PruebaVozYConexion(unittest.TestCase):
    def test_voz_predeterminada_y_onecore(self):
        from asistente.voz import PREFIJO_ONECORE, MotorSAPI, listar_voces_sapi

        voces = dict(listar_voces_sapi())
        self.assertTrue(any(k.startswith(PREFIJO_ONECORE) for k in voces), voces)
        m = MotorSAPI("", 0)
        self.assertIn("Spanish", m.voz_actual())
        onecore = next(k for k in voces if k.startswith(PREFIJO_ONECORE))
        m.ajustar(onecore, 2)
        self.assertEqual(m.voz_actual(), onecore[len(PREFIJO_ONECORE):])

    def test_conexion(self):
        from asistente import conexion

        self.assertIsInstance(conexion.hay_internet(), bool)
        frase = conexion.describir_conexion()
        self.assertIn("modo avión", frase)
        self.assertIn("internet", frase)


class PruebaInicioAutomatico(unittest.TestCase):
    def test_activar_y_desactivar(self):
        antes = inicio_automatico.esta_activo()
        try:
            inicio_automatico.activar()
            self.assertTrue(inicio_automatico.esta_activo())
            self.assertIn("iniciar.pyw", inicio_automatico.comando())
            self.assertIn("pythonw.exe", inicio_automatico.comando())
            inicio_automatico.desactivar()
            self.assertFalse(inicio_automatico.esta_activo())
        finally:
            inicio_automatico.aplicar(antes)


class PruebaVentana(unittest.TestCase):
    def test_ventana_se_crea_y_guarda(self):
        import wx

        from asistente.bandeja import crear_icono
        from asistente.ventana_config import VentanaConfiguracion, VozAvanzada

        app = wx.App()
        c = Configuracion(Path(DATOS) / "config-ventana.ini")
        v = VentanaConfiguracion(None, c)
        etiquetas = [h.GetLabel() for h in v.panel.GetChildren()]
        textos = " / ".join(etiquetas)
        orden = ["Iniciar", "Tecla para hablar", "Micrófono", "Voz:", "Sonidos de aviso",
                 # Desde 0.2.3 la IA tiene su propia ventana, con la lista de servicios.
                 "inteligencias artificiales", "Editar órdenes", "Forma de confirmar", "Colores",
                 "Quién usa este computador", "Donaciones y registro",
                 # Nuevos en 0.2.3.
                 "Atajos de teclado", "Calendario y agenda", "Diccionario", "Ayuda y contacto"]
        posiciones = [textos.replace("&", "").find(t) for t in orden]
        self.assertTrue(all(p >= 0 for p in posiciones), posiciones)
        self.assertEqual(posiciones, sorted(posiciones))
        v.iniciar.SetValue(True)
        v.confirmar.SetSelection(2)
        v.guardar_en(c)
        self.assertTrue(c.get("general", "iniciar_al_encender"))
        self.assertEqual(c.get("ordenes", "confirmacion"), "frase")
        v.Destroy()
        d = VozAvanzada(None, "", 0)
        self.assertGreater(d.voz.GetCount(), 1)
        d.Destroy()
        from asistente.ventana_config import CombinacionesChasquidos

        d = CombinacionesChasquidos(None, {})
        self.assertEqual(d.valores()["error"], "3")
        d.Destroy()
        self.assertTrue(crear_icono().IsOk())
        app.Destroy()


if __name__ == "__main__":
    unittest.main()
