# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Pruebas de lo nuevo en la versión 0.2.3 (version-0.2.3.md): atajos con Control
derecho, consola, fechas, agenda, calculadora, chistes, recetas, canto, saludo y
despedidas, diccionario, inteligencias artificiales y calendarios preparados.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import bz2
import datetime
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import RCTRL, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import (VERSION, agenda, atajos, calculadora, calendarios, diccionario,  # noqa: E402
                       entretencion, fechas, numeros, proveedores_ia)
from asistente.agenda import Agenda  # noqa: E402
from asistente.configuracion import PROYECTO, Configuracion  # noqa: E402
from asistente.teclado import VK_ESCAPE, Detector  # noqa: E402

HOY = datetime.date(2026, 12, 7)  # lunes
EN_WINDOWS = sys.platform == "win32"


def nucleo_con_agenda(ajustes=None):
    n = nuevo_nucleo(ajustes)
    n.agenda = Agenda(Path(tempfile.mkdtemp()) / "agenda.json")
    n.acciones.simular = False  # la agenda es de prueba; no se abre ni escribe nada más
    return n


def dice(n, frase):
    n.voz.dichos.clear()
    n.procesar_escrito(frase)
    return " ".join(n.voz.dichos)


class PruebaVersion(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split("."))), (0, 2, 3))  # 0.2.10: se compara como números


class PruebaNumeros(unittest.TestCase):
    def test_palabras_a_cifras(self):
        self.assertEqual(numeros.palabras_a_cifras("veinticinco por cuatro"), "25 por 4")
        self.assertEqual(numeros.palabras_a_cifras("mil novecientos setenta y tres"), "1973")
        self.assertEqual(numeros.palabras_a_cifras("dos mil veintiséis"), "2026")
        self.assertEqual(numeros.palabras_a_cifras("en una semana"), "en una semana")
        self.assertEqual(numeros.palabras_a_cifras("tres coma cinco"), "3.5")

    def test_numero_a_texto(self):
        self.assertEqual(numeros.numero_a_texto(100.0), "100")
        self.assertEqual(numeros.numero_a_texto(33.33), "33,33")
        self.assertEqual(numeros.numero_a_texto(12000), "12.000")


class PruebaCalculadora(unittest.TestCase):
    def test_cuentas(self):
        self.assertEqual(calculadora.responder("cuánto es 25 por 4"), "Da 100.")
        self.assertEqual(calculadora.responder("cuánto es veinticinco por cuatro"), "Da 100.")
        self.assertEqual(calculadora.responder("cuánto es 100 dividido en 3"),
                         "Da 33,33, redondeado a dos decimales.")
        self.assertEqual(calculadora.responder("dos más dos por tres"), "Da 8.")
        self.assertEqual(calculadora.responder("diez menos cuatro"), "Da 6.")

    def test_division_por_cero(self):
        self.assertEqual(calculadora.responder("cuánto es 5 dividido por cero"), "No se puede dividir por cero.")

    def test_no_es_cuenta(self):
        self.assertIsNone(calculadora.responder("por favor dime la hora"))
        self.assertIsNone(calculadora.responder("abre música"))


class PruebaFechas(unittest.TestCase):
    def r(self, texto):
        return fechas.responder(texto, HOY)

    def test_dias_relativos(self):
        self.assertEqual(self.r("qué día es mañana"), "Mañana es martes 8 de diciembre.")
        self.assertEqual(self.r("qué día fue ayer"), "Ayer fue domingo 6 de diciembre.")
        self.assertEqual(self.r("a cuánto estamos el próximo martes"), "Es el martes 8 de diciembre.")
        self.assertEqual(self.r("qué fecha es en tres días"), "Es el jueves 10 de diciembre.")
        self.assertIn("7 de enero de 2027", self.r("a cuánto estamos el próximo mes"))

    def test_dia_de_la_semana(self):
        self.assertEqual(self.r("qué día cae el veinte de diciembre"), "El 20 de diciembre es domingo.")
        self.assertEqual(self.r("qué día fue el once de septiembre de mil novecientos setenta y tres"),
                         "El 11 de septiembre de 1973 fue martes.")

    def test_faltan_y_entre(self):
        self.assertIn("Faltan 18 días", self.r("cuántos días faltan para navidad"))
        self.assertIn("78 días", self.r("cuántos días hay entre el primero de enero y el veinte de marzo"))
        self.assertIn("tiene 36 años",
                      self.r("cuántos años tiene alguien que nació el tres de mayo de mil novecientos noventa"))

    def test_feriados_de_chile(self):
        lista = dict((f, n) for f, n in fechas.feriados_chile(2026))
        self.assertEqual(lista[datetime.date(2026, 4, 3)], "Viernes Santo")
        self.assertEqual(lista[datetime.date(2026, 9, 18)], "Fiestas Patrias")
        self.assertEqual(lista[datetime.date(2026, 6, 21)], "Día Nacional de los Pueblos Indígenas")
        # San Pedro y San Pablo 2027 cae martes: pasa al lunes 28.
        self.assertIn(datetime.date(2027, 6, 28), dict(fechas.feriados_chile(2027)))
        self.assertIn("Inmaculada Concepción", self.r("cuándo es el próximo feriado"))
        self.assertIn("Navidad", self.r("qué feriados hay en diciembre"))
        self.assertTrue(self.r("es feriado el ocho de diciembre").startswith("Sí"))

    def test_solsticio(self):
        self.assertTrue(all(fechas.solsticio_invierno(a).day in (20, 21) for a in range(2021, 2051)))

    def test_otras(self):
        self.assertEqual(self.r("qué año es"), "Estamos en 2026.")
        self.assertEqual(self.r("cuántos días tiene febrero"), "Febrero de 2026 tiene 28 días.")
        self.assertEqual(self.r("dos mil veintiocho es bisiesto"), "2028 sí es bisiesto.")

    def test_no_es_fecha(self):
        for texto in ("qué hora es", "abre música", "cuéntame un chiste", "qué tengo el martes"):
            self.assertIsNone(self.r(texto), texto)

    def test_hora(self):
        self.assertEqual(fechas.buscar_hora("a las 3 y media de la tarde")[0], datetime.time(15, 30))
        self.assertEqual(fechas.buscar_hora("a las 10")[0], datetime.time(10, 0))
        self.assertEqual(fechas.decir_hora(datetime.time(15, 30)), "a las 3 y media de la tarde")


class PruebaEntenderNuevas(unittest.TestCase):
    def setUp(self):
        self.n = nuevo_nucleo()

    def accion(self, frase):
        i = self.n.entendedor.entender(frase)
        self.assertIsNotNone(i, frase)
        return i.orden.accion

    def test_ordenes(self):
        casos = {
            "qué día es mañana": "fecha", "cuántos días faltan para navidad": "fecha",
            "qué día es": "dia", "qué hora es": "hora",
            "cuánto es 25 por 4": "calcular", "dos más dos": "calcular",
            "recuérdame el martes a las 10 ir al médico": "agenda_nueva",
            "qué tengo hoy": "agenda_consulta", "qué tengo el martes": "agenda_consulta",
            "cuándo es mi próximo evento": "agenda_proximo",
            "borra el último evento": "agenda_borrar_ultimo",
            "qué significa zapallo": "diccionario", "define casa": "diccionario",
            "cuéntame un chiste": "chiste", "dime un chiste negro": "chiste_negro",
            "qué sabes de comedia": "manifiesto", "dame una receta": "receta", "otra receta": "receta",
            "léeme los ingredientes": "ingredientes", "siguiente paso": "paso",
            "canta una canción": "cantar", "pon música": "musica", "abre música": "abrir",
            "recomendaciones": "recomendaciones", "ayuda y contacto": "ayuda_contacto",
        }
        for frase, accion in casos.items():
            self.assertEqual(self.accion(frase), accion, frase)

    def test_chiste_negro_escondido_en_la_ayuda(self):
        self.n.procesar_texto("ayuda")
        self.assertNotIn("negro", self.n.voz.dichos[-1])
        self.assertIn("cuéntame un chiste", self.n.voz.dichos[-1])


class PruebaAgenda(unittest.TestCase):
    def test_interpretar(self):
        titulo, inicio, todo = agenda.interpretar_nuevo("recuérdame el martes a las 10 ir al médico", HOY)
        self.assertEqual((titulo, inicio, todo), ("ir al médico", datetime.datetime(2026, 12, 8, 10), False))
        titulo, inicio, todo = agenda.interpretar_nuevo("anota en la agenda el veinte de diciembre "
                                                        "cumpleaños de Juan", HOY)
        self.assertEqual(titulo, "cumpleaños de Juan")
        self.assertTrue(todo)
        self.assertIsNone(agenda.interpretar_nuevo("recuérdame algo", HOY))

    def test_crear_consultar_mover_y_borrar(self):
        n = nucleo_con_agenda()
        manana = datetime.date.today() + datetime.timedelta(days=1)
        self.assertIn("Anoté: ir al médico", dice(n, "recuérdame mañana a las 10 ir al médico"))
        self.assertEqual(len(n.agenda.eventos), 1)
        self.assertIn("ir al médico", dice(n, "qué tengo mañana"))
        self.assertIn("ir al médico", dice(n, "cuándo es mi próximo evento"))
        self.assertIn("lo cambié", dice(n, "mueve ir al médico al " + fechas.DIAS[manana.weekday()]
                                        + " a las once"))
        self.assertEqual(n.agenda.eventos[0].inicio.hour, 11)
        # Borrar siempre pregunta antes.
        self.assertIn("¿Borro de la agenda", dice(n, "borra el evento ir al médico"))
        self.assertEqual(len(n.agenda.eventos), 1)
        dice(n, "no")
        self.assertEqual(len(n.agenda.eventos), 1)
        dice(n, "borra el último evento")
        dice(n, "sí")
        self.assertEqual(n.agenda.eventos, [])

    def test_borrar_algo_que_no_esta(self):
        n = nucleo_con_agenda()
        self.assertIn("No encontré", dice(n, "borra el evento fiesta"))
        self.assertIsNone(n.pendiente)

    def test_ics_ida_y_vuelta(self):
        a = Agenda(Path(tempfile.mkdtemp()) / "agenda.json")
        a.agregar("Médico; control, anual", datetime.datetime(2027, 1, 5, 10, 30))
        a.agregar("Cumpleaños", datetime.datetime(2027, 2, 1, 9), todo_el_dia=True)
        ruta = Path(tempfile.mkdtemp()) / "agenda.ics"
        self.assertEqual(a.exportar_ics(ruta), 2)
        texto = ruta.read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", texto)
        self.assertIn("SUMMARY:Médico\\; control\\, anual", texto)
        b = Agenda(Path(tempfile.mkdtemp()) / "agenda.json")
        self.assertEqual(b.importar_ics(ruta), 2)
        self.assertEqual(b.importar_ics(ruta), 0)  # no repite
        titulos = {e.titulo: e for e in b.eventos}
        self.assertEqual(titulos["Médico; control, anual"].inicio, datetime.datetime(2027, 1, 5, 10, 30))
        self.assertTrue(titulos["Cumpleaños"]["todo_el_dia"])

    def test_leer_ics_de_otro_calendario(self):
        texto = ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:abc@google.com\r\nDTSTART:20270310T150000Z\r\n"
                 "SUMMARY:Reunión con un título muy largo que se dobla en dos líneas porque pasa de los\r\n"
                 "  setenta y cinco\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
        (uid, titulo, inicio, todo), = agenda.leer_ics(texto)
        self.assertEqual(uid, "abc@google.com")
        self.assertTrue(titulo.endswith("de los setenta y cinco"))
        self.assertFalse(todo)

    def test_avisos(self):
        n = nucleo_con_agenda()
        ahora = datetime.datetime.now()
        n.agenda.agregar("tomar agua", ahora + datetime.timedelta(minutes=1))
        n.revisar_agenda(ahora=ahora)
        self.assertNotIn("Recordatorio", " ".join(n.voz.dichos))
        n.revisar_agenda(ahora=ahora + datetime.timedelta(minutes=2))
        self.assertIn("Recordatorio: tomar agua", n.voz.dichos[-1])
        self.assertIn("agenda", n.sonidos.tocados)  # 0.2.8: sonido propio de la agenda
        n.voz.dichos.clear()
        n.revisar_agenda(ahora=ahora + datetime.timedelta(minutes=3))  # no se repite
        self.assertEqual(n.voz.dichos, [])

    def test_aviso_antes(self):
        n = nucleo_con_agenda({("agenda", "aviso_minutos"): "15"})
        ahora = datetime.datetime.now()
        n.agenda.agregar("reunión", ahora + datetime.timedelta(minutes=10))
        n.revisar_agenda(ahora=ahora)
        self.assertIn("Recordatorio: reunión", n.voz.dichos[-1])


class PruebaEntretencion(unittest.TestCase):
    def test_chistes_en_orden_sin_repetir(self):
        n = nuevo_nucleo()
        normales = entretencion.leer_chistes()["normales"]
        self.assertEqual(len(normales), 10)
        contados = [dice(n, "cuéntame un chiste") for _ in range(10)]
        self.assertEqual(contados, normales)
        self.assertIn("No me sé ningún chiste más", dice(n, "cuéntame un chiste"))

    def test_chistes_negros_solo_con_su_orden(self):
        n = nuevo_nucleo()
        negros = entretencion.leer_chistes()["negros"]
        self.assertEqual(len(negros), 5)
        for _ in range(10):
            self.assertNotIn(dice(n, "cuéntame un chiste"), negros)
        # Se acabaron los normales: aunque queden negros, dice que no sabe más.
        self.assertIn("No me sé ningún chiste más", dice(n, "otro chiste"))
        self.assertEqual(dice(n, "cuéntame un chiste negro"), negros[0])

    def test_chistes_marcados_como_provisorios(self):
        texto = (PROYECTO / "chistes.ini").read_text(encoding="utf-8")
        self.assertEqual(texto.count("provisorio = si"), 15)

    def test_recetas(self):
        recetas = entretencion.leer_recetas()
        self.assertGreaterEqual(len(recetas), 5)
        texto = (PROYECTO / "recetas.ini").read_text(encoding="utf-8").lower()
        # Sin ingredientes de origen animal, y sin decirlo al presentarlas.
        for palabra in ("carne", "pollo", "huevo", "leche", "mantequilla", "manteca", "queso", "vegano"):
            self.assertNotIn(palabra, texto, palabra)
        n = nuevo_nucleo()
        self.assertIn("Primero pídeme una receta", dice(n, "siguiente paso"))
        self.assertTrue(dice(n, "dame una receta").startswith("Porotos granados."))
        self.assertIn("Ingredientes de Porotos granados", dice(n, "léeme los ingredientes"))
        self.assertTrue(dice(n, "siguiente paso").startswith("Paso 1:"))
        self.assertTrue(dice(n, "siguiente paso").startswith("Paso 2:"))
        self.assertTrue(dice(n, "repite el paso").startswith("Paso 2:"))
        self.assertTrue(dice(n, "otra receta").startswith("Charquicán"))

    def test_ciclo_del_canto(self):
        n = nuevo_nucleo()
        primera = dice(n, "canta una canción")
        self.assertIn("no soy muy bueno cantando", primera)
        self.assertIn("reproductor del sistema", primera)
        self.assertEqual(dice(n, "canta"), "Ya, no insistas más, por favor.")
        dice(n, "canta")
        self.assertIn(("cantar", "canto-3.wav"), n.acciones.anotado)
        dice(n, "canta")
        self.assertIn(("cantar", "canto-4.wav"), n.acciones.anotado)
        self.assertIn("No me sé más canciones", dice(n, "canta"))
        self.assertIn("no soy muy bueno", dice(n, "canta"))  # vuelve a empezar
        for nombre in ("canto-3.wav", "canto-4.wav"):
            self.assertTrue((PROYECTO / "sonidos" / "canto" / nombre).exists())

    def test_musica_menciona_el_reproductor(self):
        self.assertIn("reproductor del sistema", dice(nuevo_nucleo(), "pon música"))

    def test_manifiesto_provisorio(self):
        self.assertIn("viene pronto", dice(nuevo_nucleo(), "qué sabes de humor").lower())


class PruebaSaludoYDespedida(unittest.TestCase):
    def test_saludo(self):
        n = nuevo_nucleo({("perfil", "tipo_equipo"): "personal", ("perfil", "nombre"): "Panky"})
        n.manejar("listo")
        self.assertRegex(n.voz.dichos[-1], r"^Buen(os días|as tardes|as noches), Panky\. Kuruf listo\.$")
        self.assertEqual(entretencion.saludo_segun_hora(datetime.datetime(2026, 1, 1, 8)), "Buenos días")
        self.assertEqual(entretencion.saludo_segun_hora(datetime.datetime(2026, 1, 1, 23)), "Buenas noches")

    def test_despedidas(self):
        self.assertEqual(len(entretencion.DESPEDIDAS), 10)
        n = nuevo_nucleo()
        n.procesar_texto("salir")
        self.assertIn(n.voz.dichos[-1], entretencion.DESPEDIDAS)
        self.assertTrue(n.terminado.is_set())
        self.assertIn(entretencion.despedida(random.Random(1)), entretencion.DESPEDIDAS)

    def test_despedidas_desactivadas(self):
        n = nuevo_nucleo({("general", "despedidas"): False})
        n.manejar("tecla", "cerrar")
        self.assertEqual(n.voz.dichos[-1], "Hasta luego.")


class PruebaAtajos(unittest.TestCase):
    def detector(self, n=None):
        d = Detector()
        d.atajos = atajos.mapa(Configuracion(Path(tempfile.mkdtemp()) / "c.ini"), {"bloq_mayus", "insert"})
        return d

    def test_mapa_por_defecto(self):
        d = self.detector()
        self.assertEqual(d.atajos, {0x7A: "atajo_titulo", 0x7B: "atajo_consola", 0x2D: "atajo_configuracion",
                                    0x52: "atajo_recomendaciones", VK_ESCAPE: "atajo_cerrar",
                                    0x54: "atajo_tutorial",  # Control derecho + T, nuevo en 0.2.4
                                    0x20: "atajo_dictar",  # Control derecho + Barra espaciadora, 0.2.6
                                    0x55: "atajo_ultimo", 0x4C: "atajo_leer_dictado",  # U y L, 0.2.8
                                    0x4D: "atajo_microfono", 0x78: "atajo_salida"})  # M y F9, 0.2.9

    def test_tecla_de_nvda(self):
        self.assertEqual(atajos.tecla_configuracion_automatica({"bloq_mayus", "insert"}), "insert")
        self.assertEqual(atajos.tecla_configuracion_automatica({"bloq_mayus"}), "insert")
        self.assertEqual(atajos.tecla_configuracion_automatica({"insert"}), "bloq_mayus")

    @unittest.skipUnless(EN_WINDOWS, "nvda.ini es de Windows")
    def test_leer_nvda_ini(self):
        carpeta = Path(tempfile.mkdtemp())
        for valor, esperado in (("7", {"bloq_mayus", "insert"}), ("6", {"insert"}), ("1", {"bloq_mayus"})):
            (carpeta / "nvda.ini").write_text(
                f"[general]\n\tlanguage = es\n[speech]\n\t[[oneCore]]\n\tvoice = x\n"
                f"[keyboard]\n\tkeyboardLayout = laptop\n\tNVDAModifierKeys = {valor}\n", encoding="utf-8")
            self.assertEqual(atajos.teclas_nvda(carpeta / "nvda.ini"), esperado)
        self.assertEqual(atajos.teclas_nvda(carpeta / "no-existe.ini"), {"insert"})

    def test_atajos_con_control_derecho(self):
        d = self.detector()
        d.evento(RCTRL, True, 1000)
        self.assertEqual(d.evento(0x7A, True, 1050), (["atajo_titulo"], True))  # F11, se bloquea
        self.assertEqual(d.evento(0x7A, False, 1060), ([], True))
        d.evento(RCTRL, False, 1100)
        # Sin Control derecho, F11 llega normal al programa.
        self.assertEqual(d.evento(0x7A, True, 2000), ([], False))

    def test_escape_cancela_o_pregunta_cerrar(self):
        d = self.detector()
        d.esperando_confirmacion = True
        d.evento(RCTRL, True, 1000)
        self.assertEqual(d.evento(VK_ESCAPE, True, 1050), (["cancelar"], True))
        d.evento(VK_ESCAPE, False, 1060)
        d.evento(RCTRL, False, 1100)
        d.esperando_confirmacion = False
        d.evento(RCTRL, True, 2000)
        self.assertEqual(d.evento(VK_ESCAPE, True, 2050), (["atajo_cerrar"], True))

    def test_nucleo_atajo_cerrar(self):
        n = nuevo_nucleo()
        preguntado = []
        n.al_preguntar_cerrar = lambda: preguntado.append(True)
        n._preguntar("¿Algo?", lambda: None)
        n.manejar("tecla", "atajo_cerrar")  # había algo esperando: solo cancela
        self.assertIsNone(n.pendiente)
        self.assertEqual(preguntado, [])
        n.manejar("tecla", "atajo_cerrar")
        self.assertEqual(preguntado, [True])
        self.assertFalse(n.terminado.is_set())

    def test_nucleo_otros_atajos(self):
        n = nuevo_nucleo()
        abiertos = []
        n.al_abrir_consola = lambda: abiertos.append("consola")
        n.manejar("tecla", "atajo_consola")
        n.manejar("tecla", "atajo_configuracion")
        self.assertEqual(abiertos, ["consola"])
        self.assertTrue(n.configuracion_abierta)
        # Desde 0.2.4, F11 dice también el nombre del programa.
        with mock.patch("asistente.lectura.donde", return_value=("Bloc de notas", "Documento - Bloc de notas")):
            n.manejar("tecla", "atajo_titulo")
        self.assertEqual(n.voz.dichos[-1], "Bloc de notas: Documento - Bloc de notas")
        n.manejar("tecla", "atajo_recomendaciones")
        self.assertIn("Control derecho más F11", n.voz.dichos[-1])
        n.manejar("tecla", "atajo_recomendaciones")
        self.assertTrue(n.voz.dichos[-1].startswith("Órdenes:"))

    def test_consola_responde_preguntas(self):
        n = nuevo_nucleo()
        hechos = []
        n._preguntar("¿Sigo?", lambda: hechos.append(1))
        n.procesar_escrito("sí")
        self.assertEqual(hechos, [1])
        oidos = []
        n.oyentes_decir.append(oidos.append)
        n.procesar_escrito("qué día es")
        self.assertTrue(oidos and oidos[-1].startswith("Hoy es"))


class PruebaDiccionario(unittest.TestCase):
    WIKITEXTO = """== {{lengua|es}} ==
=== {{sustantivo masculino|es}} ===
;1 {{csem|botánica}}: {{taxón|Curcubita}} {{plm|calabaza}} (planta).
{{ámbito|Chile}}
;2 {{csem|alimentos}}: [[fruto|Fruto]] de esta planta, el cual es comestible.<ref>algo</ref>
;3: Persona [[torpe]] e incapaz.
== {{lengua|en}} ==
;1: Something in English.
"""

    def test_definiciones(self):
        d = diccionario.definiciones_de_wikitexto(self.WIKITEXTO)
        self.assertEqual(d, ["Curcubita calabaza (planta).",
                             "Fruto de esta planta, el cual es comestible.", "Persona torpe e incapaz."])

    def test_responder_sin_internet_de_verdad(self):
        with mock.patch.object(diccionario, "_buscar_internet", return_value=["Fruto comestible."]), \
                mock.patch.object(diccionario, "diccionario_local", return_value=None):
            self.assertEqual(diccionario.responder("zapallo"), "zapallo: Fruto comestible. Fuente: Wikcionario.")
        with mock.patch.object(diccionario, "_buscar_internet", return_value=[]), \
                mock.patch.object(diccionario, "diccionario_local", return_value=None):
            self.assertIn("No encontré", diccionario.responder("xyzzy"))

    def test_limpiar_palabra(self):
        self.assertEqual(diccionario.limpiar_palabra("la palabra zapallo?"), "zapallo")

    def test_diccionario_local_desde_volcado(self):
        from asistente import diccionario_local

        xml = ("<mediawiki xmlns='http://www.mediawiki.org/xml/export-0.11/'><page><title>zapallo</title>"
               "<ns>0</ns><revision><text>" + self.WIKITEXTO.replace("<", "&lt;") + "</text></revision></page>"
               "<page><title>Ayuda:Algo</title><ns>12</ns><revision><text>x</text></revision></page></mediawiki>")
        carpeta = Path(tempfile.mkdtemp())
        volcado = carpeta / "volcado.xml.bz2"
        volcado.write_bytes(bz2.compress(xml.encode("utf-8")))
        salida = carpeta / "diccionario.sqlite"
        self.assertEqual(diccionario_local.construir(volcado, salida), 1)
        with mock.patch.object(diccionario, "archivos_locales", return_value=[salida]):
            self.assertEqual(diccionario.buscar("zapallo")[2], "Persona torpe e incapaz.")

    def test_sin_internet_avisa(self):
        n = nuevo_nucleo()
        n.hay_internet = lambda: False
        with mock.patch.object(diccionario, "diccionario_local", return_value=None):
            n.procesar_texto("qué significa zapallo")
        self.assertIn("No hay conexión a internet", n.voz.dichos[-1])


class PruebaPreparados(unittest.TestCase):
    def test_proveedores_ia(self):
        claves = [p.clave for p in proveedores_ia.PROVEEDORES]
        for clave in ("deepseek", "huggingface", "openrouter", "groq", "gemini", "mistral", "claude",
                      "openai", "compatible", "ollama", "lmstudio"):
            self.assertIn(clave, claves)
        self.assertEqual(proveedores_ia.proveedor("deepseek").direccion, "https://api.deepseek.com")
        self.assertEqual(proveedores_ia.proveedor("local").clave, "ollama")  # valor de versiones anteriores

    def test_calendarios_sin_conectar(self):
        for clave in ("google", "outlook", "icloud", "caldav", "ics"):
            ok, texto = calendarios.conectar(clave)
            self.assertFalse(ok)
            self.assertIn("todavía no funciona", texto)

    @unittest.skipUnless(EN_WINDOWS, "Administrador de credenciales de Windows")
    def test_claves_cifradas(self):
        from asistente import credenciales

        credenciales.guardar("prueba", "test-023", "clave-de-prueba")
        try:
            self.assertEqual(credenciales.leer("prueba", "test-023"), "clave-de-prueba")
        finally:
            credenciales.borrar("prueba", "test-023")
        self.assertEqual(credenciales.leer("prueba", "test-023"), "")

    def test_empaquetado_incluye_lo_nuevo(self):
        texto_win = (PROYECTO / "empaquetar" / "construir_windows.py").read_text(encoding="utf-8")
        texto_deb = (PROYECTO / "empaquetar" / "construir_deb.py").read_text(encoding="utf-8")
        for archivo in ("chistes.ini", "recetas.ini", "manifiesto.txt"):
            self.assertIn(archivo, texto_win)
            self.assertIn(archivo, texto_deb)
        self.assertIn("python3-dateparser", texto_deb)
        iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")
        self.assertIn("Instalación &liviana (recomendada)", iss)
        self.assertIn("instalacion.txt", iss)


if __name__ == "__main__":
    unittest.main()
