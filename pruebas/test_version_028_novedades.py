# Kuruf, asistente de voz accesible. GPL 2 o posterior.
"""Pruebas de lo nuevo en 0.2.8 (además de test_version_028.py): autocorrector, órdenes
escritas con errores, historial de la consola, última acción, nombres de dispositivos,
actualizaciones, sonidos, colores, atajos, descripciones e instalador."""

import configparser
import hashlib
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_asistente import DATOS, nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente import actualizaciones, atajos, colores, consola, ed25519, historial  # noqa: E402
from asistente import nombres_dispositivos as nd  # noqa: E402
from asistente import sonidos  # noqa: E402
from asistente.autocorrector import Autocorrector, distancia, sin_tildes  # noqa: E402
from asistente.configuracion import PROYECTO, Configuracion  # noqa: E402

PROGRAMAS = ["Chrome", "Brave", "Bloc de notas", "Kuruf"]


class PruebaAutocorrector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = Path(tempfile.mkdtemp())
        cls.a = Autocorrector("es", lambda: PROGRAMAS + ["abre", "hora", "teclado"], cls.carpeta)
        cls.a.preparar(en_segundo_plano=False)

    def test_correcciones_tipicas(self):
        for mal, bien in [("crom", "Chrome"), ("grasias", "gracias"), ("cancion", "canción"),
                          ("tecldo", "teclado"), ("nesesito", "necesito"), ("bamos", "vamos")]:
            with self.subTest(mal=mal):
                self.assertEqual(self.a.corregir(mal), bien)

    def test_respeta_mayuscula_inicial(self):
        self.assertEqual(self.a.corregir("Holaa"), "Hola")

    def test_palabras_bien_escritas_no_cambian(self):
        for palabra in ["casa", "Chrome", "abre", "computador", "12"]:
            with self.subTest(palabra=palabra):
                self.assertIsNone(self.a.corregir(palabra))

    def test_sugerencias_para_elegir(self):
        lista = self.a.sugerencias("caza")
        self.assertIsInstance(lista, list)
        self.assertNotIn("caza", lista)

    def test_agregar_palabra_propia(self):
        carpeta = Path(tempfile.mkdtemp())
        a = Autocorrector("es", None, carpeta)
        a.preparar(en_segundo_plano=False)
        self.assertFalse(a.conocida("Kurufito"))
        a.agregar("Kurufito")
        self.assertTrue(a.conocida("Kurufito"))
        self.assertIsNone(a.corregir("Kurufito"))
        otra = Autocorrector("es", None, carpeta)  # queda guardada para la próxima vez
        otra.preparar(en_segundo_plano=False)
        self.assertTrue(otra.conocida("Kurufito"))

    def test_diccionario_tiene_muchas_palabras_y_es_liviano(self):
        archivo = PROYECTO / "diccionarios" / "palabras_es.huellas.npy"
        self.assertTrue(archivo.exists())
        self.assertLess(archivo.stat().st_size, 8_000_000)
        self.assertIn("murciélago", self.a.diccionario)
        self.assertNotIn("qwrtzx", self.a.diccionario)

    def test_ayudas(self):
        self.assertEqual(sin_tildes("Canción Ñandú"), "cancion nandu")
        self.assertEqual(distancia("crom", "chrom", 2), 1)
        self.assertEqual(distancia("ab", "ba", 2), 1)  # transposición


class PruebaOrdenesEscritas(unittest.TestCase):
    def setUp(self):
        self.n = nuevo_nucleo()
        self.e = self.n.entendedor

    def test_sin_tildes_y_con_mayusculas(self):
        for texto in ["QUE HORA ES", "que hora es", "Qué Hora Es"]:
            with self.subTest(texto=texto):
                intencion, _ = self.e.entender_escrito(texto)
                self.assertIsNotNone(intencion)
                self.assertEqual(intencion.orden.clave, "hora")

    def test_errores_pequenos(self):
        intencion, corregido = self.e.entender_escrito("qe ora es")
        self.assertIsNotNone(intencion)
        self.assertEqual(intencion.orden.clave, "hora")
        intencion, _ = self.e.entender_escrito("abrr crom")
        self.assertEqual(intencion.orden.clave, "abrir")

    def test_palabra_dudosa_se_avisa(self):
        self.n.procesar_escrito("zzzz qwerty")
        self.assertIn("zzzz", self.n.voz.dichos[-1])


class PruebaHistorialConsola(unittest.TestCase):
    def test_flechas_como_powershell(self):
        h = consola.HistorialConsola(Path(tempfile.mkdtemp()))
        for o in ["qué hora es", "abre chrome", "qué día es"]:
            h.agregar(o)
        self.assertEqual(h.anterior(), "qué día es")
        self.assertEqual(h.anterior(), "abre chrome")
        self.assertEqual(h.anterior(), "qué hora es")
        self.assertIsNone(h.anterior())
        self.assertEqual(h.siguiente(), "abre chrome")
        self.assertEqual(h.siguiente(), "qué día es")
        self.assertEqual(h.siguiente(), "")

    def test_se_guarda_en_la_carpeta_de_datos(self):
        carpeta = Path(tempfile.mkdtemp())
        consola.HistorialConsola(carpeta).agregar("abre brave")
        self.assertEqual(consola.HistorialConsola(carpeta).ordenes, ["abre brave"])

    def test_repetida_pasa_al_final(self):
        h = consola.HistorialConsola(Path(tempfile.mkdtemp()))
        for o in ["a1", "b2", "a1"]:
            h.agregar(o)
        self.assertEqual(h.ordenes, ["b2", "a1"])

    def test_tab_completa_sin_tildes(self):
        h = consola.HistorialConsola(Path(tempfile.mkdtemp()))
        h.agregar("qué hora es")
        self.assertEqual(h.sugerencias("que h"), ["qué hora es"])
        self.assertIn("qué día es", h.sugerencias("QUE D", extra=["qué día es"]))

    def test_eco_de_palabras(self):
        config = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        self.assertFalse(consola.debe_decir_palabras(config, hay_lector=True, nvda_palabras=True))
        self.assertTrue(consola.debe_decir_palabras(config, hay_lector=True, nvda_palabras=False))
        self.assertTrue(consola.debe_decir_palabras(config, hay_lector=False, nvda_palabras=False))
        config.set("consola", "eco_palabras", "nunca")
        self.assertFalse(consola.debe_decir_palabras(config, hay_lector=False, nvda_palabras=False))

    def test_nvda_dice_palabras(self):
        ini = Path(tempfile.mkdtemp()) / "nvda.ini"
        ini.write_text("[keyboard]\n\tspeakTypedWords = True\n", encoding="utf-8")
        self.assertTrue(consola.nvda_dice_palabras(ini))
        ini.write_text("[keyboard]\n\tspeakTypedCharacters = False\n", encoding="utf-8")
        self.assertFalse(consola.nvda_dice_palabras(ini))

    def test_ultima_palabra(self):
        self.assertEqual(consola.ultima_palabra("abre crom", 9), (5, "crom"))


class PruebaUltimaAccion(unittest.TestCase):
    def test_guarda_diez_y_retrocede(self):
        h = historial.Historial()
        for i in range(12):
            h.anotar(f"acción {i}")
        self.assertEqual(len(h), 10)
        self.assertEqual(h.siguiente(ahora=100), (1, "acción 11"))
        self.assertEqual(h.siguiente(ahora=101), (2, "acción 10"))
        self.assertEqual(h.siguiente(ahora=500), (1, "acción 11"))  # pasó el tiempo: vuelve a empezar

    def test_se_pasa_del_principio(self):
        h = historial.Historial()
        h.anotar("una")
        h.siguiente(ahora=1)
        self.assertEqual(h.siguiente(ahora=2)[1], None)

    def test_que_hiciste(self):
        n = nuevo_nucleo()
        n.procesar_escrito("qué hora es")
        n.procesar_escrito("qué hiciste")
        self.assertIn("qué hora es", n.voz.dichos[-1])

    def test_nada_todavia(self):
        n = nuevo_nucleo()
        n.procesar_escrito("qué hiciste")
        self.assertIn("nada", n.voz.dichos[-1].lower())


class PruebaNombresDispositivos(unittest.TestCase):
    MICS = ["Varios micrófonos (Realtek High Definition Audio)",
            "Mic in at front panel (black) (Realtek High Definition Audio)"]

    def test_nombres_simples_numerados(self):
        simples = nd.nombres_simples(self.MICS)
        self.assertEqual([s[0] for s in simples], [1, 2])
        self.assertEqual(simples[0][1], "micrófono del notebook")
        self.assertEqual(simples[1][1], "micrófono de la entrada delantera")

    def test_duplicados_llevan_numero(self):
        simples = nd.nombres_simples(["Micrófono USB (A)", "Micrófono USB (B)"])
        self.assertNotEqual(simples[0][1], simples[1][1])

    def test_buscar_por_numero_y_palabra(self):
        simples = nd.nombres_simples(self.MICS)
        self.assertEqual(nd.buscar("cambia al micrófono 2", simples)[0], 2)
        self.assertEqual(nd.buscar("el número dos", simples)[0], 2)
        self.assertIsNone(nd.buscar("micrófono 7", simples))

    def test_apodos(self):
        apodos = nd.Apodos(Path(tempfile.mkdtemp()))
        apodos.poner(nd.ENTRADA, self.MICS[1], "mi micrófono")
        simples = nd.nombres_simples(self.MICS, apodos=apodos)
        self.assertEqual(simples[1][1], "mi micrófono")
        self.assertEqual(nd.separar_apodo("'mi micrófono' al micrófono 2")[:2], ("mi micrófono", "micrófono 2"))
        self.assertEqual(nd.separar_apodo("la tele a la salida 3")[2], nd.SALIDA)

    def test_salidas_en_ingles(self):
        self.assertIn("headphones", nd.nombre_corto("Auriculares USB", nd.SALIDA, "en").lower())


class PruebaActualizaciones(unittest.TestCase):
    def test_versiones(self):
        self.assertTrue(actualizaciones.es_mas_nueva("0.2.10", "0.2.9"))
        self.assertFalse(actualizaciones.es_mas_nueva("v0.2.8", "0.2.8"))
        self.assertFalse(actualizaciones.es_mas_nueva("0.2.7", "0.2.8"))

    def test_buscar_ignora_borradores_y_pruebas(self):
        releases = [{"tag_name": "v0.3.0", "prerelease": True, "body": "prueba"},
                    {"tag_name": "v0.2.9", "body": "## Novedades\n- **Más rápido**"},
                    {"tag_name": "v0.4.0", "draft": True}]
        nueva = actualizaciones.buscar(False, releases, "0.2.8")
        self.assertEqual(nueva["version"], "0.2.9")
        self.assertEqual(nueva["resumen"], "Novedades Más rápido")
        self.assertEqual(actualizaciones.buscar(True, releases, "0.2.8")["version"], "0.3.0")
        self.assertIsNone(actualizaciones.buscar(False, releases, "0.2.9"))

    def test_resumen_empieza_en_novedades(self):
        cuerpo = ("## Kuruf 0.2.9 (en pruebas)\n\n**Kuruf** es un asistente de voz.\n\n"
                  "### Novedades de la 0.2.9\n\n- Arreglo del micrófono.")
        self.assertEqual(actualizaciones.resumen(cuerpo), "Novedades de la 0.2.9 Arreglo del micrófono.")
        self.assertEqual(actualizaciones.resumen("Solo texto"), "Solo texto")

    def test_contexto_seguro_verifica_y_suma_certifi(self):
        import ssl
        contexto = actualizaciones.contexto_seguro()
        self.assertEqual(contexto.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(contexto.check_hostname)
        with mock.patch("urllib.request.urlopen") as abrir:
            actualizaciones._abrir("https://ejemplo.invalid")
        self.assertIsInstance(abrir.call_args.kwargs["context"], ssl.SSLContext)

    def test_elegir_archivo(self):
        assets = [{"name": "Kuruf-0.2.9-portable.zip"}, {"name": "Kuruf-0.2.9-instalador.exe"},
                  {"name": "kuruf_0.2.9_amd64.deb"}]
        self.assertEqual(actualizaciones.elegir_archivo(assets, "windows")["name"], "Kuruf-0.2.9-instalador.exe")
        self.assertEqual(actualizaciones.elegir_archivo(assets, "portable")["name"], "Kuruf-0.2.9-portable.zip")
        self.assertEqual(actualizaciones.elegir_archivo(assets, "linux")["name"], "kuruf_0.2.9_amd64.deb")

    def _firmado(self, contenido, nombre="Kuruf-0.2.9-instalador.exe"):
        privada = bytes(range(32))
        publica = ed25519.clave_publica(privada)
        archivo = Path(tempfile.mkdtemp()) / nombre
        archivo.write_bytes(contenido)
        sumas = f"{hashlib.sha256(contenido).hexdigest()}  {nombre}\n"
        firma = ed25519.firmar(privada, sumas.encode("utf-8")).hex()
        return archivo, {"name": nombre, "size": len(contenido)}, sumas, firma, publica

    def test_verificar_bien(self):
        archivo, asset, sumas, firma, publica = self._firmado(b"kuruf" * 1000)
        self.assertTrue(actualizaciones.verificar(archivo, asset, sumas, firma, publica))

    def test_firma_mala(self):
        archivo, asset, sumas, firma, publica = self._firmado(b"kuruf")
        mala = ("00" if firma[:2] != "00" else "11") + firma[2:]
        with self.assertRaises(actualizaciones.ErrorActualizacion):
            actualizaciones.verificar(archivo, asset, sumas, mala, publica)

    def test_archivo_cambiado(self):
        archivo, asset, sumas, firma, publica = self._firmado(b"kuruf")
        archivo.write_bytes(b"KURUF")
        with self.assertRaises(actualizaciones.ErrorActualizacion):
            actualizaciones.verificar(archivo, asset, sumas, firma, publica)

    def test_tamano_distinto(self):
        archivo, asset, sumas, firma, publica = self._firmado(b"kuruf")
        asset["size"] = 999
        with self.assertRaises(actualizaciones.ErrorActualizacion):
            actualizaciones.verificar(archivo, asset, sumas, firma, publica)

    def test_clave_del_proyecto_distinta_de_donaciones(self):
        texto = (PROYECTO / "asistente" / "donaciones.py").read_text(encoding="utf-8") \
            if (PROYECTO / "asistente" / "donaciones.py").exists() else ""
        self.assertNotIn(actualizaciones.CLAVE_PUBLICA.hex(), texto)
        self.assertEqual(len(actualizaciones.CLAVE_PUBLICA), 32)

    def test_descarga_avisa_cada_25(self):
        datos = b"x" * 1000

        class Respuesta(io.BytesIO):
            headers = {"Content-Length": str(len(datos))}

            def read(self, n=-1):
                return super().read(min(n, 100) if n and n > 0 else n)

        avisos = []
        destino = Path(tempfile.mkdtemp()) / "a.bin"
        with mock.patch.object(actualizaciones, "_abrir", return_value=Respuesta(datos)):
            actualizaciones.descargar("http://x", destino, avisos.append)
        self.assertEqual(avisos, [25, 50, 75])
        self.assertEqual(destino.read_bytes(), datos)

    def test_sin_internet_se_intenta_el_mes_siguiente(self):
        import datetime

        config = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        self.assertFalse(actualizaciones.toca_revisar(config))  # apagado por defecto (decisión segura)
        config.set("actualizaciones", "automaticas", True)
        self.assertTrue(actualizaciones.toca_revisar(config))
        ahora = datetime.datetime(2026, 12, 8)
        config.set("actualizaciones", "ultima_revision", "2026-12-01T10:00:00")
        self.assertFalse(actualizaciones.toca_revisar(config, ahora))
        config.set("actualizaciones", "ultima_revision", "2026-11-01T10:00:00")
        self.assertTrue(actualizaciones.toca_revisar(config, ahora))

    def test_leer_sumas(self):
        s = "a" * 64 + "  *Kuruf.exe\nbasura\n" + "B" * 64 + " kuruf.deb\n"
        self.assertEqual(actualizaciones.leer_sumas(s), {"Kuruf.exe": "a" * 64, "kuruf.deb": "b" * 64})


class PruebaSonidos(unittest.TestCase):
    def test_hay_texto_para_cada_sonido(self):
        from asistente.textos import t

        for clave in sonidos.IDENTIFICABLES:
            with self.subTest(clave=clave):
                self.assertNotEqual(t(f"sonidoid.{clave}"), f"sonidoid.{clave}")

    def test_reglas_sube_y_baja(self):
        import numpy as np

        def tono_medio(muestras, desde, hasta):
            trozo = np.asarray(muestras[int(len(muestras) * desde):int(len(muestras) * hasta)], dtype=float)
            cruces = np.count_nonzero(np.diff(np.signbit(trozo)))
            return cruces / max(len(trozo), 1)

        sube = sonidos.muestras_identificable("empezar")
        baja = sonidos.muestras_identificable("terminar")
        self.assertGreater(tono_medio(sube, 0.6, 0.9), tono_medio(sube, 0.1, 0.4))
        self.assertLess(tono_medio(baja, 0.6, 0.9), tono_medio(baja, 0.1, 0.4))

    def test_se_generan_los_archivos(self):
        carpeta = Path(tempfile.mkdtemp())
        sonidos.generar_identificables(carpeta)
        for clave in sonidos.IDENTIFICABLES:
            self.assertTrue((carpeta / "identificables" / f"{clave}.wav").exists(), clave)

    def test_tabla_sonidos_md(self):
        texto = (PROYECTO / "sonidos.md").read_text(encoding="utf-8")
        for clave in sonidos.IDENTIFICABLES:
            self.assertIn(f"| {clave} |", texto)

    def test_ensename_los_sonidos(self):
        n = nuevo_nucleo()
        n.procesar_escrito("enséñame los sonidos")
        self.assertTrue(any("sonidos" in d for d in n.voz.dichos))


class PruebaColores(unittest.TestCase):
    def test_contraste_al_menos_7(self):
        for modo in ("kuruf", "oscuro", "alto_contraste"):
            fondo, letras, campo, letras_campo = colores.PALETAS[modo]
            with self.subTest(modo=modo):
                self.assertGreaterEqual(colores.contraste(fondo, letras), 7)
                self.assertGreaterEqual(colores.contraste(campo, letras_campo), 7)
                self.assertGreaterEqual(colores.contraste(fondo, colores.COLOR_FOCO), 7)

    def test_diseno_nuevo_por_defecto(self):
        config = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        self.assertEqual(config.get("general", "colores"), "kuruf")
        self.assertEqual(config.get("general", "tamano_letra"), "24")
        colores.configurar(config)
        self.assertGreaterEqual(colores.opciones["letra"], 24)

    def test_alto_contraste_de_windows_manda(self):
        with mock.patch.object(colores, "windows_alto_contraste", return_value=True):
            self.assertIsNone(colores.modo_efectivo("kuruf"))


class PruebaAtajos(unittest.TestCase):
    def test_sin_choques(self):
        config = Configuracion(Path(tempfile.mkdtemp()) / "c.ini")
        teclas = [atajos.tecla_de(config, a) for a in atajos.ATAJOS]
        usadas = [t for t in teclas if t not in ("desactivado",)]
        self.assertEqual(len(usadas), len(set(usadas)), teclas)

    def test_nuevos_con_textos(self):
        from asistente.textos import t

        for clave in ("ultimo", "leer_dictado", "sugerencias"):
            self.assertNotEqual(t(f"atajo.{clave}"), f"atajo.{clave}")

    def test_leer_dictado_deja_pasar_la_tecla_con_lector(self):
        from asistente import teclado

        self.assertIn("atajo_leer_dictado", teclado.ATAJOS_SIN_LECTOR)


class PruebaTextos(unittest.TestCase):
    def _claves(self, archivo):
        cp = configparser.ConfigParser(delimiters=("=",), interpolation=None)
        cp.optionxform = str
        cp.read(PROYECTO / archivo, encoding="utf-8-sig")
        return {k: v for s in cp.sections() for k, v in cp[s].items()}

    def test_mismas_claves_en_los_dos_idiomas(self):
        es, en = self._claves("textos_es.ini"), self._claves("textos_en.ini")
        self.assertEqual(sorted(set(es) - set(en)), [])

    def test_todas_las_claves_usadas_existen(self):
        es = self._claves("textos_es.ini")
        faltan = set()
        for archivo in (PROYECTO / "asistente").glob("*.py"):
            texto = archivo.read_text(encoding="utf-8")
            for clave in re.findall(r'\bt\(\s*"((?:actualizar|ultimo|consola|desc|sonidoid|dispositivo|'
                                    r'autocorrector|dictado|ayuda|config)\.[a-z_0-9]+)"', texto):
                if clave not in es:
                    faltan.add(clave)
            for clave in re.findall(r'self\._d\([^,]+,\s*"([a-z_0-9]+)"\)', texto):
                if f"desc.{clave}" not in es:
                    faltan.add(f"desc.{clave}")
        self.assertEqual(sorted(faltan), [])

    def test_ayuda_y_tutorial_hablan_de_lo_nuevo(self):
        from asistente import tutorial

        n = nuevo_nucleo()
        with mock.patch("asistente.lectores.lector_activo", return_value="nvda"):
            texto = tutorial.texto_completo(n.config)
            ayuda = n.acciones._recomendaciones_028("Control derecho")
        self.assertIn("Bloq Mayús más flecha arriba", texto)
        self.assertIn("Bloq Mayús más Shift más flecha arriba", ayuda)
        self.assertIn("Control derecho más U", texto)
        with mock.patch("asistente.lectores.lector_activo", return_value=None):
            self.assertIn("Control derecho más L", tutorial.texto_completo(n.config))


class PruebaInstalador(unittest.TestCase):
    def setUp(self):
        self.iss = (PROYECTO / "empaquetar" / "instalador.iss").read_text(encoding="utf-8-sig")

    def test_detecta_version_instalada(self):
        for texto in ("function VersionInstalada", "function CompararVersiones", "RevisarVersionInstalada",
                      "BotonReparar", "BotonActualizar", "BotonInstalarAntigua", "MB_DEFBUTTON2"):
            self.assertIn(texto, self.iss)

    def test_reabre_tras_actualizar(self):
        self.assertIn('Parameters: "--actualizado"', self.iss)
        self.assertIn("{param:REABRIR|0}", self.iss)

    def test_estilo_oscuro_y_letra_grande(self):
        self.assertIn("WizardStyle=modern dark", self.iss)
        self.assertRegex(self.iss, r"es\.DialogFontSize=1[4-9]")

    def test_en_silencio_no_pregunta(self):
        i = self.iss.index("function RevisarVersionInstalada")
        self.assertIn("if WizardSilent then", self.iss[i:i + 600])


if __name__ == "__main__":
    unittest.main()
