# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.6 (version-0.2.6.md): dictado en casillas,
búsqueda de archivos, búsqueda en internet, Wikipedia, información del archivo
marcado, redes, Bluetooth, sonido y micrófonos, y la configuración avanzada.

No usan internet ni cambian nada del equipo: los servicios y el sistema se
reemplazan por funciones falsas.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import configparser
import datetime
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import RCTRL, VozFalsa, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import (VERSION, atajos, buscar_archivos, dictado, info_archivo, internet,  # noqa: E402
                       servicios, sistema, textos, tutorial, wikipedia)
from asistente.configuracion import PROYECTO, Configuracion  # noqa: E402
from asistente.entender import Entendedor  # noqa: E402
from asistente.teclado import VK_ESCAPE, Detector  # noqa: E402

EN_WINDOWS = sys.platform == "win32"
LCTRL, ESPACIO, LETRA_A = 0xA2, 0x20, 0x41


def valores(archivo):
    cp = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    cp.optionxform = str
    cp.read(PROYECTO / archivo, encoding="utf-8-sig")
    return {clave: valor for seccion in cp.sections() for clave, valor in cp.items(seccion)}


class OidoDictado:
    """Oído falso que "escucha" el texto que se le dio."""

    listo = True

    def __init__(self, texto=""):
        self.texto = texto
        self.escuchando = False
        self.empezado = 0

    def empezar(self, nombre=""):
        self.escuchando = True
        self.empezado += 1

    def terminar(self):
        self.escuchando = False
        return self.texto

    def cancelar(self):
        self.escuchando = False


def nucleo_dictado(texto, editable=True, ajustes=None):
    n = nuevo_nucleo(ajustes)
    n.oido = OidoDictado(texto)
    n.foco_editable = lambda: editable
    n.ventana_activa = lambda: 1234
    n.escrito = []
    n.escribir_dictado = lambda piezas: n.escrito.append(piezas)
    n.acciones.simular = False
    n.acciones._hacer = lambda tipo, dato, f: f()
    return n


# ====================================================================== versión

class PruebaVersion(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 6))


# ====================================================================== dictado

class PruebaConvertirDictado(unittest.TestCase):
    def test_signos(self):
        self.assertEqual(dictado.convertir("hola coma cómo estás punto bien"),
                         [("texto", "hola, cómo estás. Bien")])

    def test_nueva_linea_y_parrafo(self):
        self.assertEqual(dictado.convertir("uno nueva línea dos nuevo párrafo tres"),
                         [("texto", "uno\nDos\n\nTres")])

    def test_punto_y_coma_y_dos_puntos(self):
        self.assertEqual(dictado.convertir("lista dos puntos pan punto y coma leche"),
                         [("texto", "lista: pan; leche")])

    def test_borra_la_ultima_palabra_dentro_del_dictado(self):
        self.assertEqual(dictado.convertir("hola mundo borra la última palabra amigo"),
                         [("texto", "hola amigo")])

    def test_borra_la_ultima_palabra_sola(self):
        self.assertEqual(dictado.convertir("borra la última palabra"), [("borrar_palabra", 1)])
        self.assertEqual(dictado.convertir("borra la última palabra borra la última palabra"),
                         [("borrar_palabra", 2)])

    def test_vacio(self):
        self.assertEqual(dictado.convertir(""), [])

    def test_ingles(self):
        self.assertEqual(dictado.convertir("hello comma world period", "en"), [("texto", "hello, world.")])

    def test_describir(self):
        self.assertEqual(dictado.describir([("texto", "a\nb")]), "a (nueva línea) b")
        self.assertEqual(dictado.describir([("borrar_palabra", 1)]), "borrar la última palabra")


class PruebaFocoEditable(unittest.TestCase):
    def test_reglas(self):
        d = dictado.decidir
        self.assertTrue(d((dictado.CONTROL_EDIT, True, True, False, "Edit"), False))
        self.assertFalse(d((dictado.CONTROL_EDIT, True, True, True, "Edit"), False))     # solo lectura
        self.assertFalse(d((dictado.CONTROL_EDIT, False, True, False, "Edit"), False))   # deshabilitado
        self.assertFalse(d((dictado.CONTROL_DOCUMENT, True, True, True, ""), False))     # página web
        self.assertTrue(d((dictado.CONTROL_DOCUMENT, True, False, None, ""), True))      # Word con cursor
        self.assertTrue(d((dictado.CONTROL_COMBOBOX, True, True, False, ""), False))     # barra de direcciones
        self.assertFalse(d((50000, True, False, None, "Button"), False))                 # un botón
        self.assertIsNone(d(None, False))
        self.assertTrue(d(None, True))

    @unittest.skipUnless(EN_WINDOWS, "UI Automation solo en Windows")
    def test_ui_automation_responde(self):
        props = dictado.propiedades_foco()
        self.assertTrue(props is None or isinstance(props[0], int))


class PruebaTeclaDictar(unittest.TestCase):
    def detector(self):
        d = Detector(RCTRL, 450)
        d.atajos = {ESPACIO: "atajo_dictar"}
        return d

    def test_mantener_y_soltar_la_barra(self):
        d = self.detector()
        self.assertEqual(d.evento(RCTRL, True, 0), ([], False))
        self.assertEqual(d.evento(ESPACIO, True, 10), (["dictar_empezar"], True))
        self.assertEqual(d.evento(ESPACIO, True, 40), ([], True))       # repetición: bloqueada
        self.assertEqual(d.evento(ESPACIO, False, 900), (["dictar_terminar"], True))
        self.assertEqual(d.evento(RCTRL, False, 950), ([], False))      # no cuenta como toque

    def test_soltar_primero_control(self):
        d = self.detector()
        d.evento(RCTRL, True, 0)
        d.evento(ESPACIO, True, 10)
        self.assertEqual(d.evento(RCTRL, False, 500), (["dictar_terminar"], False))
        self.assertEqual(d.evento(ESPACIO, False, 520), ([], True))     # la barra no llega sola al programa

    def test_escape_cancela(self):
        d = self.detector()
        d.evento(RCTRL, True, 0)
        d.evento(ESPACIO, True, 10)
        self.assertEqual(d.evento(VK_ESCAPE, True, 100), (["dictar_cancelar"], True))
        self.assertEqual(d.evento(ESPACIO, False, 200), ([], True))

    def test_control_izquierdo_y_barra_sola_siguen_igual(self):
        d = self.detector()
        self.assertEqual(d.evento(LCTRL, True, 0), ([], False))
        self.assertEqual(d.evento(ESPACIO, True, 10), ([], False))
        self.assertEqual(d.evento(ESPACIO, False, 20), ([], False))
        self.assertEqual(d.evento(LCTRL, False, 30), ([], False))

    def test_atajo_por_defecto_y_se_puede_cambiar(self):
        c = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        self.assertEqual(atajos.mapa(c, {"bloq_mayus"}).get(ESPACIO), "atajo_dictar")
        c.set("atajos", "dictar", "d")
        m = atajos.mapa(c, {"bloq_mayus"})
        self.assertNotIn(ESPACIO, m)
        self.assertEqual(m[ord("D")], "atajo_dictar")
        c.set("atajos", "dictar", "desactivado")
        self.assertNotIn("atajo_dictar", atajos.mapa(c, {"bloq_mayus"}).values())


class PruebaDictarEnNucleo(unittest.TestCase):
    def test_aqui_no_se_puede_escribir(self):
        n = nucleo_dictado("hola", editable=False)
        n._tecla("dictar_empezar")
        self.assertEqual(n.voz.dichos[-1], "Aquí no se puede escribir.")
        self.assertEqual(n.oido.empezado, 0)
        n._tecla("dictar_terminar")
        self.assertEqual(n.escrito, [])

    def test_confirmar_y_escribir(self):
        n = nucleo_dictado("hola coma mundo")
        n._tecla("dictar_empezar")
        self.assertEqual(n.oido.empezado, 1)
        n._tecla("dictar_terminar")
        self.assertTrue(n.voz.dichos[-1].startswith("Voy a escribir: hola, mundo."))
        self.assertEqual(n.escrito, [])
        n.confirmar()
        self.assertEqual(n.escrito, [[("texto", "hola, mundo")]])

    def test_cancelar_no_escribe(self):
        n = nucleo_dictado("hola")
        n._tecla("dictar_empezar")
        n._tecla("dictar_terminar")
        n.cancelar()
        self.assertEqual(n.escrito, [])

    def test_sin_confirmar(self):
        n = nucleo_dictado("hola", ajustes={("dictado", "sin_confirmar"): True})
        n._tecla("dictar_empezar")
        n._tecla("dictar_terminar")
        self.assertEqual(n.escrito, [[("texto", "hola")]])

    def test_foco_desconocido_deja_dictar(self):
        n = nucleo_dictado("hola", editable=None, ajustes={("dictado", "sin_confirmar"): True})
        n._tecla("dictar_empezar")
        n._tecla("dictar_terminar")
        self.assertEqual(n.escrito, [[("texto", "hola")]])

    def test_segundo_dictado_separado_por_espacio(self):
        n = nucleo_dictado("hola", ajustes={("dictado", "sin_confirmar"): True})
        for _ in range(2):
            n._tecla("dictar_empezar")
            n._tecla("dictar_terminar")
        self.assertEqual(n.escrito[1], [("texto", " hola")])

    def test_ventana_cambio(self):
        n = nucleo_dictado("hola")
        n._tecla("dictar_empezar")
        n._tecla("dictar_terminar")
        n.ventana_activa = lambda: 999
        n.confirmar()
        self.assertEqual(n.escrito, [])
        self.assertIn("La ventana cambió", n.voz.dichos[-1])

    def test_cancelar_mientras_dicta(self):
        n = nucleo_dictado("hola")
        n._tecla("dictar_empezar")
        n._tecla("dictar_cancelar")
        self.assertFalse(n.oido.escuchando)
        n._tecla("dictar_terminar")
        self.assertEqual(n.escrito, [])


# ====================================================================== entender

class PruebaEntenderOrdenesNuevas(unittest.TestCase):
    CASOS_ES = {
        "busca el archivo presupuesto": "buscar_archivo", "busca mis fotos de diciembre": "buscar_archivo",
        "busca documentos que digan manifiesto": "buscar_archivo", "abre el primero": "resultado_abrir",
        "abre el número dos": "resultado_abrir_numero", "lee más resultados": "resultados_mas",
        "muéstralos en el explorador": "resultados_explorador",
        "busca en internet recetas de humitas": "buscar_internet", "googlea el clima de Santiago": "buscar_internet",
        "busca en YouTube Los Prisioneros": "buscar_internet", "qué es la fotosíntesis": "wikipedia_que_es",
        "quién fue Violeta Parra": "wikipedia", "explícame la Revolución Francesa": "wikipedia",
        "lee más": "leer_mas", "abre en el navegador": "abrir_navegador", "dime la ruta": "archivo_ruta",
        "ruta completa": "archivo_ruta", "carpeta contenedora": "archivo_carpeta",
        "en qué carpeta está": "archivo_carpeta", "abre la carpeta": "archivo_abrir_carpeta",
        "qué tamaño tiene": "archivo_tamano", "qué tamaño tiene el número dos": "archivo_tamano",
        "qué formato es": "archivo_formato", "qué tipo de archivo es": "archivo_formato",
        "cuándo se modificó": "archivo_fecha", "copia la ruta": "archivo_copiar_ruta",
        "dónde está instalado brave": "donde_instalado", "a qué red estoy conectado": "red_actual",
        "hay internet": "hay_internet", "lista las redes wifi": "redes_wifi", "conéctate a micasa": "conectar_red",
        "está encendido el bluetooth": "bluetooth_estado", "enciende el bluetooth": "bluetooth_encender",
        "apaga el bluetooth": "bluetooth_apagar", "qué dispositivos bluetooth están conectados": "bluetooth_dispositivos",
        "qué salida de sonido estoy usando": "sonido_salida", "cambia la salida a audífonos": "sonido_cambiar",
        "silencia el sonido": "silenciar_sonido", "volumen actual": "volumen_actual",
        "qué micrófono estoy usando": "microfono_actual", "lista los micrófonos": "microfonos_lista",
        "cambia al micrófono realtek": "microfono_cambiar", "silencia el micrófono": "microfono_silenciar",
        "activa el micrófono": "microfono_activar", "prueba el micrófono": "microfono_probar",
        "qué tiempo hace": "clima", "clima en valparaíso": "clima_en", "valor del dólar": "monedas",
        "noticias": "noticias", "pon radio bío bío": "radio", "farmacias de turno": "farmacias",
        "último sismo": "sismos", "tengo correos nuevos": "correo", "configuración avanzada": "config_avanzada",
    }
    VIEJAS = {"qué hora es": "hora", "qué día es": "dia", "abre la carpeta de música": "abrir",
              "abre chrome": "abrir", "qué significa zapallo": "significado", "cuéntame un chiste": "chiste",
              "quién eres": "nombre", "cuánto es 2 más 2": "calcular", "qué sabes de comedia": "manifiesto",
              "busca la palabra casa": "significado", "sube el volumen": "subir_volumen",
              "baja el volumen": "bajar_volumen", "abre la configuración": "configuracion",
              "qué tengo hoy": "agenda_consulta", "cuántos días faltan para navidad": "fecha"}
    CASOS_EN = {"find the file budget": "buscar_archivo", "open number two": "resultado_abrir_numero",
                "search the internet for pancakes": "buscar_internet", "what is photosynthesis": "wikipedia_que_es",
                "who was violeta parra": "wikipedia", "tell me the path": "archivo_ruta",
                "what network am i connected to": "red_actual", "mute the sound": "silenciar_sonido",
                "what's the weather": "clima", "what time is it": "hora", "what is your name": "nombre",
                "open chrome": "abrir"}

    def revisar(self, entendedor, casos):
        for frase, esperada in casos.items():
            with self.subTest(frase=frase):
                i = entendedor.entender(frase)
                self.assertIsNotNone(i)
                self.assertEqual(i.orden.clave, esperada)

    def test_espanol(self):
        self.revisar(Entendedor(), self.CASOS_ES)

    def test_las_viejas_no_cambian(self):
        self.revisar(Entendedor(), self.VIEJAS)

    def test_ingles(self):
        self.revisar(Entendedor(PROYECTO / "ordenes_en.ini"), self.CASOS_EN)

    def test_todas_las_nuevas_tienen_accion(self):
        n = nuevo_nucleo()
        for archivo in ("ordenes.ini", "ordenes_en.ini"):
            for o in Entendedor(PROYECTO / archivo).ordenes:
                with self.subTest(archivo=archivo, orden=o.clave):
                    self.assertTrue(hasattr(n.acciones, "accion_" + o.accion))

    def test_mismas_ordenes_en_los_dos_idiomas(self):
        es = {o.clave for o in Entendedor(PROYECTO / "ordenes.ini").ordenes}
        en = {o.clave for o in Entendedor(PROYECTO / "ordenes_en.ini").ordenes}
        nuevas = {"buscar_archivo", "wikipedia", "archivo_ruta", "red_actual", "bluetooth_estado",
                  "sonido_cambiar", "microfono_cambiar", "config_avanzada", "clima", "correo"}
        self.assertTrue(nuevas <= es and nuevas <= en)


# ====================================================================== buscar archivos

class PruebaBuscarArchivos(unittest.TestCase):
    HOY = datetime.date(2026, 12, 8)

    def test_interpretar(self):
        p = buscar_archivos.interpretar("busca el archivo presupuesto", self.HOY)
        self.assertEqual((p.nombre, p.tipo, p.contenido), ("presupuesto", "", ""))
        p = buscar_archivos.interpretar("busca mis fotos de diciembre", self.HOY)
        self.assertEqual((p.tipo, p.desde, p.hasta), ("foto", datetime.date(2026, 12, 1), datetime.date(2027, 1, 1)))
        p = buscar_archivos.interpretar("busca mis fotos de marzo de 2024", self.HOY)
        self.assertEqual(p.desde, datetime.date(2024, 3, 1))
        p = buscar_archivos.interpretar("busca documentos que digan manifiesto", self.HOY)
        self.assertEqual((p.tipo, p.contenido, p.nombre), ("documento", "manifiesto", ""))
        p = buscar_archivos.interpretar("busca mis fotos de enero", datetime.date(2026, 12, 8))
        self.assertEqual(p.desde, datetime.date(2026, 1, 1))
        p = buscar_archivos.interpretar("busca mis fotos de diciembre", datetime.date(2026, 6, 1))
        self.assertEqual(p.desde, datetime.date(2025, 12, 1))  # diciembre que ya pasó

    def test_numero_de_resultado(self):
        n = buscar_archivos.numero_de_resultado
        self.assertEqual(n("abre el número dos"), 2)
        self.assertEqual(n("abre el segundo"), 2)
        self.assertEqual(n("dime la ruta del número uno"), 1)
        self.assertEqual(n("abre el último"), -1)
        self.assertEqual(n("open number three"), 3)
        self.assertIsNone(n("qué tamaño tiene una foto"))
        self.assertIsNone(n("dime la ruta"))

    def test_consulta_sql(self):
        p = buscar_archivos.interpretar("busca mis fotos de diciembre", self.HOY)
        sql = buscar_archivos.consulta_sql(p, [r"C:\Users\x\Pictures"])
        self.assertIn("SCOPE='file:C:/Users/x/Pictures'", sql)
        self.assertIn("System.Kind = 'picture'", sql)
        self.assertIn("System.ItemDate >= '2026-12-01 00:00:00'", sql)
        self.assertIn("System.ItemUrl", sql)
        p = buscar_archivos.Pedido(contenido="l'amour")
        self.assertIn("FREETEXT('l''amour')", buscar_archivos.consulta_sql(p, ["C:/a"]))
        p = buscar_archivos.interpretar("busca la canción Gracias a la Vida", self.HOY)
        self.assertEqual((p.tipo, p.nombre), ("cancion", "gracias vida"))  # "a" y "la" son relleno
        p = buscar_archivos.interpretar("busca documentos que digan corazón", self.HOY)
        self.assertEqual(p.contenido, "corazón")

    def test_ruta_de_url(self):
        self.assertEqual(buscar_archivos.ruta_de_url("file:C:/Users/x/a%20b.txt"), str(Path("C:/Users/x/a b.txt")))

    def test_busqueda_simple(self):
        carpeta = Path(tempfile.mkdtemp())
        (carpeta / "Presupuesto 2026.xlsx").write_text("x")
        (carpeta / "sub").mkdir()
        (carpeta / "sub" / "presupuesto viejo.docx").write_text("x")
        (carpeta / "foto.jpg").write_text("x")
        p = buscar_archivos.interpretar("busca el archivo presupuesto")
        resultados, cortado = buscar_archivos.busqueda_simple(p, [str(carpeta)])
        self.assertFalse(cortado)
        self.assertEqual(sorted(r.nombre for r in resultados), ["Presupuesto 2026.xlsx", "presupuesto viejo.docx"])
        p = buscar_archivos.interpretar("busca mis fotos")
        self.assertEqual([r.nombre for r in buscar_archivos.busqueda_simple(p, [str(carpeta)])[0]], ["foto.jpg"])

    def test_url_explorador(self):
        p = buscar_archivos.interpretar("busca el archivo presupuesto")
        url = buscar_archivos.url_explorador(p, [r"C:\Users\x\Documents"])
        self.assertTrue(url.startswith("search-ms:query=presupuesto&crumb=location:"))

    def test_decir_resultado(self):
        r = buscar_archivos.Resultado("a.txt", r"C:\Users\x\Documents", r"C:\Users\x\Documents\a.txt",
                                      datetime.datetime(2026, 12, 7, 10, 0))
        self.assertEqual(buscar_archivos.decir_resultado(1, r), "1: a.txt, en Documents, del 7 de diciembre de 2026")


class PruebaAccionesBuscar(unittest.TestCase):
    def nucleo(self, resultados, forma="indice", autorizado=True):
        n = nuevo_nucleo({("carpetas", "personales_autorizadas"): autorizado})
        n.acciones.buscar_en_disco = lambda pedido, carpetas: (resultados, forma)
        return n

    def resultados(self, cuantos):
        return [buscar_archivos.Resultado(f"archivo{i}.txt", "C:/x", f"C:/x/archivo{i}.txt",
                                          datetime.datetime(2026, 12, i % 28 + 1)) for i in range(1, cuantos + 1)]

    def test_buscar_leer_mas_y_abrir(self):
        n = self.nucleo(self.resultados(5))
        n.procesar_texto("busca el archivo informe")
        dicho = n.voz.dichos[-1]
        self.assertTrue(dicho.startswith("Encontré 5 resultados. 1: archivo1.txt"))
        self.assertIn("3: archivo3.txt", dicho)
        self.assertNotIn("4: archivo4.txt", dicho)
        n.procesar_texto("lee más resultados")
        self.assertTrue(n.voz.dichos[-1].startswith("4: archivo4.txt"))
        self.assertIn("Son todos", n.voz.dichos[-1])
        n.procesar_texto("abre el número dos")
        self.assertIn(("abrir", "C:/x/archivo2.txt"), n.acciones.anotado)
        n.procesar_texto("abre el último")
        self.assertIn(("abrir", "C:/x/archivo5.txt"), n.acciones.anotado)
        n.procesar_texto("abre el número nueve")
        self.assertEqual(n.voz.dichos[-1], "No hay un resultado número 9.")

    def test_sin_resultados_y_sin_indice(self):
        n = self.nucleo([], forma="simple")
        n.procesar_texto("busca el archivo nada")
        self.assertEqual(n.voz.dichos[-1], "La búsqueda de Windows no está disponible, así que busqué de forma "
                                           "simple, solo por nombre. No encontré archivos que coincidan.")

    def test_pide_permiso_para_carpetas_personales(self):
        n = self.nucleo(self.resultados(1), autorizado=False)
        n.procesar_texto("busca el archivo informe")
        self.assertEqual(len(n.permisos_pedidos), 1)
        self.assertTrue(n.config.get("carpetas", "personales_autorizadas"))
        self.assertTrue(n.voz.dichos[-1].startswith("Encontré un resultado."))

    def test_explorador(self):
        n = self.nucleo(self.resultados(2))
        n.procesar_texto("busca el archivo informe")
        n.procesar_texto("muéstralos en el explorador")
        self.assertTrue(any(tipo == "explorador" for tipo, _ in n.acciones.anotado))

    def test_sin_busqueda_previa(self):
        n = nuevo_nucleo()
        n.procesar_texto("abre el primero")
        self.assertIn("Primero busca un archivo", n.voz.dichos[-1])


# ====================================================================== internet y Wikipedia

class PruebaInternet(unittest.TestCase):
    def test_direcciones(self):
        self.assertEqual(internet.direccion("google", "recetas de humitas"),
                         "https://www.google.com/search?q=recetas+de+humitas")
        self.assertEqual(internet.direccion("youtube", "Los Prisioneros"),
                         "https://www.youtube.com/results?search_query=Los+Prisioneros")
        self.assertEqual(internet.direccion("wikipedia", "Chile", "es"),
                         "https://es.wikipedia.org/w/index.php?search=Chile")
        self.assertTrue(internet.direccion("duckduckgo", "a").startswith("https://duckduckgo.com/"))
        self.assertTrue(internet.direccion("bing", "a").startswith("https://www.bing.com/"))

    def test_buscador_pedido(self):
        self.assertEqual(internet.buscador_pedido("busca en YouTube Los Prisioneros"), "youtube")
        self.assertEqual(internet.buscador_pedido("googlea el clima"), "google")
        self.assertEqual(internet.buscador_pedido("busca en internet humitas"), "")

    def test_accion_usa_el_buscador_configurado(self):
        n = nuevo_nucleo({("internet", "buscador"): "duckduckgo"})
        n.hay_internet = lambda: True
        n.procesar_texto("busca en internet recetas de humitas")
        self.assertIn(("internet", "https://duckduckgo.com/?q=recetas+de+humitas"), n.acciones.anotado)
        n.procesar_texto("busca en youtube Los Prisioneros")
        self.assertIn(("internet", "https://www.youtube.com/results?search_query=Los+Prisioneros"),
                      n.acciones.anotado)

    def test_sin_internet(self):
        n = nuevo_nucleo()
        n.hay_internet = lambda: False
        n._vigilar_conexion = lambda: None
        n.procesar_texto("busca en internet recetas de humitas")
        self.assertTrue(n.voz.dichos[-1].startswith("No hay conexión a internet."))
        n.procesar_texto("quién fue Violeta Parra")
        self.assertTrue(n.voz.dichos[-1].startswith("No hay conexión a internet."))


class PruebaWikipedia(unittest.TestCase):
    TEXTO = ("Violeta Parra fue una artista chilena. Fue folclorista. " + "Más datos de su vida. " * 80).strip()

    def nucleo(self):
        n = nuevo_nucleo()
        n.hay_internet = lambda: True
        n.acciones.simular = False
        n.acciones._hacer = lambda tipo, dato, f: n.acciones.anotado.append((tipo, dato))
        return n

    def test_limpiar_tema(self):
        self.assertEqual(wikipedia.limpiar_tema("la fotosíntesis?"), "fotosíntesis")
        self.assertEqual(wikipedia.limpiar_tema("la Revolución Francesa"), "Revolución Francesa")

    def test_trozo_y_donde_sigue(self):
        inicio = wikipedia.donde_sigue(self.TEXTO, "Violeta Parra fue una artista chilena. Fue folclorista.")
        trozo, sigue = wikipedia.trozo(self.TEXTO, inicio, 100)
        self.assertTrue(trozo.startswith("Más datos"))
        self.assertTrue(trozo.endswith("."))
        self.assertGreater(sigue, inicio)

    def test_consulta_lee_mas_y_navegador(self):
        n = self.nucleo()
        datos = {"titulo": "Violeta Parra", "resumen": "Violeta Parra fue una artista chilena. Fue folclorista.",
                 "url": "https://es.wikipedia.org/wiki/Violeta_Parra", "idioma": "es", "texto": None, "leido": 0}
        with mock.patch("asistente.wikipedia.consultar", return_value=dict(datos)), \
                mock.patch("asistente.wikipedia.texto_completo", return_value=self.TEXTO):
            n.procesar_texto("quién fue Violeta Parra")
            self.assertEqual(n.voz.dichos[-1], "Según Wikipedia: Violeta Parra fue una artista chilena. "
                                               "Fue folclorista. Di: lee más, o abre en el navegador.")
            n.procesar_texto("lee más")
            self.assertTrue(n.voz.dichos[-1].startswith("Más datos de su vida."))
            n.procesar_texto("abre en el navegador")
            self.assertIn(("internet", "https://es.wikipedia.org/wiki/Violeta_Parra"), n.acciones.anotado)

    def test_palabra_que_no_esta_usa_el_diccionario(self):
        n = self.nucleo()
        with mock.patch("asistente.wikipedia.consultar", return_value=None), \
                mock.patch("asistente.diccionario.buscar", return_value=["Fruto comestible"]), \
                mock.patch("asistente.diccionario.responder", return_value="zapallo: Fruto. Fuente: Wikcionario."):
            n.procesar_texto("qué es el zapallo")
        self.assertEqual(n.voz.dichos[-1], "zapallo: Fruto. Fuente: Wikcionario.")

    def test_sin_conexion_al_consultar(self):
        n = self.nucleo()
        with mock.patch("asistente.wikipedia.consultar", side_effect=wikipedia.SinConexion()):
            n.procesar_texto("quién fue Violeta Parra")
        self.assertEqual(n.voz.dichos[-1], "No hay conexión a internet.")

    def test_qué_significa_sigue_en_el_diccionario(self):
        i = Entendedor().entender("qué significa zapallo")
        self.assertEqual(i.orden.accion, "diccionario")


# ====================================================================== archivo marcado

class PruebaInfoArchivo(unittest.TestCase):
    def test_decir_tamano(self):
        d = info_archivo.decir_tamano
        self.assertEqual(d(1), "1 byte")
        self.assertEqual(d(500), "500 bytes")
        self.assertEqual(d(1536), "1,5 kilobytes")
        self.assertEqual(d(25 * 1024 * 1024), "25 megabytes")
        self.assertEqual(d(3 * 1024 ** 3), "3 gigabytes")
        self.assertEqual(d(1536, "en"), "1.5 kilobytes")

    def test_formato(self):
        self.assertEqual(info_archivo.formato("informe.docx"), "un documento de Word, extensión DOCX")
        self.assertEqual(info_archivo.formato("foto.JPG"), "una imagen, extensión JPG")
        self.assertEqual(info_archivo.formato("canción.mp3", "en"), "music or audio, extension MP3")
        self.assertEqual(info_archivo.formato(tempfile.mkdtemp()), "una carpeta")

    def test_tamano_de_carpeta(self):
        carpeta = Path(tempfile.mkdtemp())
        (carpeta / "a.txt").write_bytes(b"x" * 100)
        (carpeta / "b").mkdir()
        (carpeta / "b" / "c.txt").write_bytes(b"x" * 50)
        self.assertEqual(info_archivo.tamano_bytes(carpeta), (150, True))

    def nucleo(self, seleccion):
        n = nuevo_nucleo()
        n.acciones.seleccion_explorador = lambda: seleccion
        return n

    def test_con_seleccion_del_explorador(self):
        archivo = Path(tempfile.mkdtemp()) / "informe.txt"
        archivo.write_bytes(b"x" * 2048)
        n = self.nucleo([str(archivo)])
        n.procesar_texto("dime la ruta")
        self.assertEqual(n.voz.dichos[-1], f"La ruta es: {archivo}")
        n.procesar_texto("qué tamaño tiene")
        self.assertEqual(n.voz.dichos[-1], "Tiene 2 kilobytes.")
        n.procesar_texto("qué formato es")
        self.assertEqual(n.voz.dichos[-1], "Es un archivo de texto, extensión TXT.")
        n.procesar_texto("en qué carpeta está")
        self.assertTrue(n.voz.dichos[-1].startswith(f"Está en la carpeta {archivo.parent.name}."))
        n.procesar_texto("cuándo se modificó")
        self.assertTrue(n.voz.dichos[-1].startswith("Se modificó el "))
        n.procesar_texto("copia la ruta")
        self.assertIn(("copiar", str(archivo)), n.acciones.anotado)
        n.procesar_texto("abre la carpeta")
        self.assertIn(("mostrar_en_carpeta", str(archivo)), n.acciones.anotado)

    def test_varios_seleccionados(self):
        a = Path(tempfile.mkdtemp()) / "a.txt"
        a.write_text("x")
        n = self.nucleo([str(a), str(a)])
        n.procesar_texto("dime la ruta")
        self.assertTrue(n.voz.dichos[-1].startswith("Hay 2 seleccionados; te digo el primero."))

    def test_sin_explorador_y_sin_seleccion(self):
        n = self.nucleo(None)
        n.procesar_texto("dime la ruta")
        self.assertTrue(n.voz.dichos[-1].startswith("No hay un archivo marcado."))
        n = self.nucleo([])
        n.procesar_texto("qué tamaño tiene")
        self.assertEqual(n.voz.dichos[-1], "No hay nada seleccionado en el Explorador.")

    def test_con_resultado_de_busqueda(self):
        archivo = Path(tempfile.mkdtemp()) / "presupuesto.xlsx"
        archivo.write_bytes(b"x" * 10)
        n = self.nucleo(None)
        n.config.set("carpetas", "personales_autorizadas", True)
        n.acciones.buscar_en_disco = lambda p, c: ([buscar_archivos.Resultado(
            archivo.name, str(archivo.parent), str(archivo), None)], "indice")
        n.procesar_texto("busca el archivo presupuesto")
        n.procesar_texto("qué formato es el número uno")
        self.assertEqual(n.voz.dichos[-1], "Es una hoja de cálculo, extensión XLSX.")
        n.procesar_texto("dime la ruta del primero")
        self.assertEqual(n.voz.dichos[-1], f"La ruta es: {archivo}")

    @unittest.skipUnless(EN_WINDOWS, "solo en Windows")
    def test_donde_esta_instalado(self):
        n = nuevo_nucleo()
        n.procesar_texto("dónde está instalado el bloc de notas")
        self.assertIn("notepad.exe", n.voz.dichos[-1].lower())
        n.procesar_texto("dónde está instalado un programa que no existe zzz")
        self.assertIn("No encontré el programa", n.voz.dichos[-1])


# ====================================================================== redes, Bluetooth, sonido

NETSH_ES = """
Hay 1 interfaz en el sistema:

    Nombre                 : Wi-Fi
    Estado                 : conectado
    SSID                   : MiCasa
    BSSID                  : 00:11:22:33:44:55
    Señal                           : 80%
"""
NETSH_EN = """
    Name                   : Wi-Fi
    State                  : connected
    SSID                   : Home
    Signal                 : 54%
"""


class PruebaSistema(unittest.TestCase):
    def test_leer_netsh(self):
        self.assertEqual(sistema.leer_interfaz_wifi(NETSH_ES), {"estado": "conectado", "ssid": "MiCasa", "senal": 80})
        self.assertEqual(sistema.leer_interfaz_wifi(NETSH_EN)["ssid"], "Home")

    def test_elegir_dispositivo(self):
        lista = [("1", "Altavoz/Auricular (Realtek High Definition Audio)"),
                 ("2", "1 - HISENSE (AMD High Definition Audio Device)"),
                 ("3", "Auriculares (JBL Tune 510BT)")]
        self.assertEqual(sistema.elegir("la tv", lista)[0], "2")
        self.assertEqual(sistema.elegir("parlantes", lista)[0], "1")
        self.assertEqual(sistema.elegir("jbl", lista)[0], "3")
        self.assertIsNone(sistema.elegir("xyzxyz", lista))

    def falso(self, n, **cambios):
        """Reemplaza funciones de sistema.py por falsas mientras dura la prueba."""
        parches = [mock.patch(f"asistente.sistema.{nombre}", valor) for nombre, valor in cambios.items()]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)

    def test_red_actual(self):
        n = nuevo_nucleo()
        self.falso(n, red_actual=lambda: {"wifi": {"ssid": "MiCasa", "senal": 80}, "cable": False})
        n.procesar_texto("a qué red estoy conectado")
        self.assertEqual(n.voz.dichos[-1], "Estás conectado al Wi-Fi MiCasa, con señal de 80 por ciento.")

    def test_conectar_red_guardada_y_nueva(self):
        n = nuevo_nucleo()
        conectadas = []
        self.falso(n, redes_guardadas=lambda: ["MiCasa", "Oficina"], conectar_red=conectadas.append,
                   abrir_config_wifi=lambda: conectadas.append("config"))
        n.acciones.simular = False
        n.acciones._hacer = lambda tipo, dato, f: f()
        n.procesar_texto("conéctate a micasa")
        self.assertTrue(n.voz.dichos[-1].startswith("¿Me conecto a la red MiCasa?"))
        n.confirmar()
        self.assertEqual(conectadas, ["MiCasa"])
        n.procesar_texto("conéctate a la red del vecino")
        self.assertEqual(conectadas, ["MiCasa", "config"])
        self.assertIn("no está guardada", n.voz.dichos[-1])

    def test_bluetooth(self):
        n = nuevo_nucleo()
        self.falso(n, bluetooth_encendido=lambda: True, bluetooth_conectados=lambda: ["JBL"])
        n.procesar_texto("está encendido el bluetooth")
        self.assertEqual(n.voz.dichos[-1], "El Bluetooth está encendido.")
        n.procesar_texto("qué dispositivos bluetooth están conectados")
        self.assertEqual(n.voz.dichos[-1], "Hay 1 conectados por Bluetooth: JBL.")
        n.procesar_texto("apaga el bluetooth")
        self.assertIn("¿Apago el Bluetooth?", n.voz.dichos[-1])

    def test_sin_bluetooth(self):
        n = nuevo_nucleo()

        def falla():
            raise sistema.NoDisponible("sin Bluetooth")
        self.falso(n, bluetooth_encendido=falla)
        n.procesar_texto("está encendido el bluetooth")
        self.assertEqual(n.voz.dichos[-1], "No encontré Bluetooth en este equipo.")

    def test_volumen_y_salida(self):
        n = nuevo_nucleo()
        self.falso(n, volumen=lambda flujo: (40, True), predeterminado=lambda flujo: ("1", "Parlantes"))
        n.procesar_texto("volumen actual")
        self.assertEqual(n.voz.dichos[-1], "El volumen está al 40 por ciento. Pero está silenciado.")
        n.procesar_texto("qué salida de sonido estoy usando")
        self.assertEqual(n.voz.dichos[-1], "El sonido sale por: Parlantes.")

    def cambio_de_salida(self):
        n = nuevo_nucleo()
        estado = {"actual": ("1", "Parlantes")}
        self.falso(n, dispositivos=lambda flujo: [("1", "Parlantes"), ("2", "Audífonos USB")],
                   predeterminado=lambda flujo: estado["actual"],
                   cambiar_predeterminado=lambda ident: estado.update(
                       actual=("1", "Parlantes") if ident == "1" else ("2", "Audífonos USB")))
        n.acciones.simular = False
        n.acciones._hacer = lambda tipo, dato, f: f()
        return n, estado

    def test_cambiar_salida_y_confirmar(self):
        n, estado = self.cambio_de_salida()
        n.procesar_texto("cambia la salida a audífonos")
        self.assertIn("¿Cambio la salida de sonido a audífonos USB?", n.voz.dichos[-1])  # 0.2.8: nombre simple
        n.confirmar()
        self.assertEqual(estado["actual"][0], "2")
        self.assertIn("Si me escuchas, aprieta Control derecho más Enter", n.voz.dichos[-1])
        n.confirmar()
        self.assertEqual(n.voz.dichos[-1], "Listo, el sonido sale por audífonos USB.")
        self.assertIsNone(n._reversa)

    def test_cambiar_salida_sin_confirmar_vuelve(self):
        n, estado = self.cambio_de_salida()
        with mock.patch("asistente.nucleo.threading.Timer") as temporizador:
            n.procesar_texto("cambia la salida a audífonos")
            n.confirmar()
            self.assertEqual(estado["actual"][0], "2")
            vencer = temporizador.call_args[0][1]
        vencer()  # pasan los 15 segundos sin confirmar
        self.assertEqual(estado["actual"][0], "1")
        self.assertEqual(n.voz.dichos[-1], "Volví a la salida anterior: Parlantes.")

    def test_cancelar_vuelve(self):
        n, estado = self.cambio_de_salida()
        with mock.patch("asistente.nucleo.threading.Timer"):
            n.procesar_texto("cambia la salida a audífonos")
            n.confirmar()
            n.cancelar()
        self.assertEqual(estado["actual"][0], "1")

    def test_microfono_silenciar_pregunta_y_explica(self):
        n = nuevo_nucleo()
        silenciados = []
        self.falso(n, silenciar=lambda flujo, s: silenciados.append((flujo, s)))
        n.acciones.simular = False
        n.acciones._hacer = lambda tipo, dato, f: f()
        n.procesar_texto("silencia el micrófono")
        self.assertEqual(silenciados, [])  # primero pregunta
        n.confirmar()
        self.assertEqual(silenciados, [(sistema.ENTRADA, True)])
        self.assertIn("abre la consola con Control derecho más F12", n.voz.dichos[-1])

    @unittest.skipUnless(EN_WINDOWS, "Core Audio solo en Windows")
    def test_core_audio_lee_sin_cambiar(self):
        salidas = sistema.dispositivos(sistema.SALIDA)
        self.assertIsInstance(salidas, list)
        if salidas:
            nivel, mudo = sistema.volumen(sistema.SALIDA)
            self.assertTrue(0 <= nivel <= 100)


# ====================================================================== servicios y configuración avanzada

RSS = b"""<?xml version="1.0"?><rss><channel><title>Mi podcast</title>
<item><title>Episodio 2</title><pubDate>Mon, 07 Dec 2026</pubDate><enclosure url="https://x/2.mp3"/></item>
<item><title>Episodio 1</title></item></channel></rss>"""


class PruebaServicios(unittest.TestCase):
    def test_todas_apagadas_por_defecto(self):
        c = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        for clave in servicios.SERVICIOS:
            with self.subTest(clave=clave):
                self.assertFalse(c.get("conexiones", f"{clave}_activa"))

    def test_lista_de_conexiones(self):
        esperadas = {"clima", "bolsa", "monedas", "noticias", "sismos", "farmacias", "transporte", "aire",
                     "deportes", "radios", "podcasts", "traductor", "correo"}
        self.assertEqual(set(servicios.SERVICIOS), esperadas)
        self.assertTrue(servicios.SERVICIOS["correo"].clave_api)
        self.assertFalse(servicios.SERVICIOS["correo"].funciona)  # solo preparada en esta versión

    def test_frase_clima(self):
        datos = {"current": {"temperature_2m": 21.4, "weather_code": 0},
                 "daily": {"temperature_2m_max": [28, 30], "temperature_2m_min": [12, 13],
                           "weather_code": [0, 61], "precipitation_probability_max": [0, 70]}}
        self.assertEqual(servicios.frase_clima("Santiago", datos),
                         "En Santiago hay 21 grados y está despejado. Hoy: máxima 28, mínima 12. "
                         "Mañana: con lluvia débil, máxima 30, mínima 13. Datos de Open-Meteo.")

    def test_frase_monedas(self):
        datos = {"dolar": {"valor": 950.12}, "uf": {"valor": 39123.5}, "euro": {"valor": 1020}}
        self.assertEqual(servicios.frase_monedas(datos, ["dolar", "uf"]),
                         "dólar: 950 pesos con 12; UF: 39.123 pesos con 50. Fuente: mindicador.cl.")

    def test_rss(self):
        self.assertEqual(servicios.leer_rss(RSS)[0], ("Episodio 2", "Mon, 07 Dec 2026", "https://x/2.mp3"))

    def test_farmacias(self):
        datos = [{"comuna_nombre": "PROVIDENCIA", "local_nombre": "FARMACIA UNO", "local_direccion": "CALLE 1",
                  "funcionamiento_hora_apertura": "09:00:00", "funcionamiento_hora_cierre": "21:00:00"},
                 {"comuna_nombre": "ÑUÑOA", "local_nombre": "OTRA", "local_direccion": "X"}]
        total, partes = servicios.farmacias("Providencia", datos=datos)
        self.assertEqual((total, partes), (1, ["Farmacia Uno, Calle 1, de 09:00 a 21:00"]))
        with self.assertRaises(servicios.SinDatos):
            servicios.farmacias("Arica", datos=datos)

    def test_niveles(self):
        self.assertEqual(servicios.nivel_aire(15), "buena")
        self.assertEqual(servicios.nivel_uv(11), "extremo")

    def test_apagada_y_preparada(self):
        n = nuevo_nucleo()
        n.hay_internet = lambda: True
        n.procesar_texto("qué tiempo hace")
        self.assertEqual(n.voz.dichos[-1], "La conexión de Clima está apagada. Actívala en la configuración avanzada.")
        n.config.set("conexiones", "correo_activa", True)
        n.procesar_texto("tengo correos nuevos")
        self.assertEqual(n.voz.dichos[-1], "La conexión de Correo electrónico está preparada, pero todavía no "
                                           "funciona: llegará en otra versión.")

    def test_clima_activado(self):
        n = nuevo_nucleo({("conexiones", "clima_activa"): True, ("conexiones", "clima_ciudad"): "Santiago"})
        n.hay_internet = lambda: True
        n.acciones.simular = False
        with mock.patch("asistente.servicios.clima", return_value="En Santiago hay 20 grados.") as clima:
            n.procesar_texto("qué tiempo hace")
            clima.assert_called_with("Santiago", "es")
            n.procesar_texto("clima en Valparaíso")
            clima.assert_called_with("Valparaíso", "es")
        self.assertEqual(n.voz.dichos[-1], "En Santiago hay 20 grados.")

    def test_servicio_sin_conexion(self):
        n = nuevo_nucleo({("conexiones", "monedas_activa"): True})
        n.hay_internet = lambda: True
        n.acciones.simular = False
        with mock.patch("asistente.servicios.monedas", side_effect=servicios.SinConexion()):
            n.procesar_texto("valor del dólar")
        self.assertEqual(n.voz.dichos[-1], "No hay conexión a internet.")

    def test_radio(self):
        n = nuevo_nucleo({("conexiones", "radios_activa"): True})
        n.hay_internet = lambda: True
        n.acciones.simular = False
        n.acciones._hacer = lambda tipo, dato, f: n.acciones.anotado.append((tipo, dato))
        with mock.patch("asistente.servicios.buscar_radio", return_value=("Radio Bío-Bío", "https://radio/x.mp3")):
            n.procesar_texto("pon radio bío bío")
        self.assertIn(("radio", "https://radio/x.mp3"), n.acciones.anotado)


class PruebaVentanas(unittest.TestCase):
    def test_ventana_avanzada_guarda(self):
        from test_version_024 import app_wx

        app_wx()
        from asistente.ventana_avanzada import ConfiguracionAvanzada

        c = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        d = ConfiguracionAvanzada(None, c)
        self.assertFalse(any(casilla.GetValue() for casilla in d.activas.values()))
        d.activas["clima"].SetValue(True)
        d.campos[("clima", "ciudad")].SetValue(" Temuco ")
        d.guardar_en(c)
        self.assertTrue(c.get("conexiones", "clima_activa"))
        self.assertEqual(c.get("conexiones", "clima_ciudad"), "Temuco")
        self.assertIn("correo", d.claves)  # el correo pide su contraseña de aplicación
        d.Destroy()

    def test_configuracion_tiene_las_opciones_nuevas(self):
        from test_version_024 import app_wx

        app_wx()
        from asistente.ventana_config import VentanaConfiguracion

        c = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        v = VentanaConfiguracion(None, c)
        v.dictado_sin_confirmar.SetValue(True)
        v.buscador.SetSelection(list(v.buscador.valores).index("youtube") if hasattr(v.buscador, "valores")
                                else 3)
        v.guardar_en(c)
        self.assertTrue(c.get("dictado", "sin_confirmar"))
        v.Destroy()


# ====================================================================== textos, tutorial y documentos

class PruebaTextos(unittest.TestCase):
    def claves_usadas(self):
        claves = set()
        for archivo in ("acciones_nuevas.py", "nucleo.py", "ventana_avanzada.py", "ventana_config.py", "tutorial.py"):
            texto = (PROYECTO / "asistente" / archivo).read_text(encoding="utf-8")
            claves |= set(re.findall(r'\bt\(f?"([a-z_]+\.[a-z_0-9]+)"', texto))
        return claves

    def test_claves_en_los_dos_idiomas(self):
        es, en = valores("textos_es.ini"), valores("textos_en.ini")
        for clave in sorted(self.claves_usadas()):
            if clave.startswith(("prefijo", "servicio.nombre_")) or "{" in clave:
                continue
            with self.subTest(clave=clave):
                self.assertIn(clave, es)
                self.assertIn(clave, en)
        for clave in servicios.SERVICIOS:
            with self.subTest(servicio=clave):
                self.assertIn(f"servicio.nombre_{clave}", es)
                self.assertIn(f"servicio.nombre_{clave}", en)
        for prefijo in ("sonido", "mic"):
            for final in ("me_escuchas", "listo", "volvi", "ya_es"):
                self.assertIn(f"{prefijo}.{final}", es)
                self.assertIn(f"{prefijo}.{final}", en)

    def test_tutorial(self):
        c = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        texto = tutorial.texto_completo(c)
        self.assertIn("Control derecho más Barra espaciadora: mientras lo mantienes apretado", texto)
        self.assertIn("En la configuración avanzada puedes activar el clima, la bolsa, el valor de las monedas "
                      "y las noticias.", texto)
        try:
            textos.usar("en")
            self.assertIn("Right Control plus Space bar", tutorial.texto_completo(c))
        finally:
            textos.usar("es")

    def test_ayuda_y_recomendaciones(self):
        n = nuevo_nucleo()
        n.procesar_texto("ayuda")
        ayuda = n.voz.dichos[-1]
        for orden in ("busca el archivo", "busca en internet", "qué es", "dime la ruta", "a qué red estoy conectado",
                      "cambia la salida a", "configuración avanzada"):
            self.assertIn(orden, ayuda)
        texto = n.acciones.recomendaciones()
        self.assertIn("Control derecho más Barra espaciadora: dictar", texto)
        self.assertIn("Para dictar en una casilla de texto", texto)

    def test_documentos(self):
        for archivo in ("LICENCIAS.md", "CREDITOS.md"):
            texto = (PROYECTO / archivo).read_text(encoding="utf-8")
            with self.subTest(archivo=archivo):
                self.assertIn("Wikipedia", texto)
                self.assertIn("CC BY-SA", texto)
                self.assertIn("Open-Meteo", texto)
        self.assertTrue((PROYECTO / "version-0.2.6.md").exists())


if __name__ == "__main__":
    unittest.main()
