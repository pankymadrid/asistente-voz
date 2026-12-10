# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Acciones nuevas de la versión 0.2.6 (las usa actuar.Acciones).

- Buscar archivos, abrir un resultado, leer más y mostrarlos en el Explorador.
- Buscar en internet y conceptos con Wikipedia.
- Información del archivo marcado y dónde está instalado un programa.
- Redes, Bluetooth, sonido y micrófonos.
- Conexiones de la configuración avanzada (clima, monedas, noticias...).

Los módulos que usan red o Windows se importan recién al usarlos (carga
tardía), para que Kuruf arranque rápido en equipos de pocos recursos.
"""

import logging
import os
import sys
import threading

from . import textos
from .textos import t

log = logging.getLogger(__name__)

EN_WINDOWS = sys.platform == "win32"


def _idioma():
    return textos.actual()


class AccionesNuevas:
    """Se mezcla con actuar.Acciones: usa self.nucleo, self.config, self._hacer, Resultado..."""

    # ================================================================ archivos

    @property
    def contexto(self):
        return self.nucleo.contexto

    def _carpetas_para_buscar(self):
        """(carpetas, Resultado de permiso o None)."""
        if not self.config.get("carpetas", "personales_autorizadas"):
            if not self.autorizado:
                return None, self._resultado(permiso=t("buscar.permiso"))
            self.config.set("carpetas", "personales_autorizadas", True)
            self._guardar_config()
        return self.carpetas_permitidas(), None

    def _resultado(self, **datos):
        from .actuar import Resultado

        return Resultado(**datos)

    def accion_buscar_archivo(self, intencion, confirmado):
        from . import buscar_archivos as ba

        pedido = ba.interpretar(intencion.texto)
        if pedido.vacio():
            return self._resultado(error=t("buscar.que_busco"))
        carpetas, permiso = self._carpetas_para_buscar()
        if permiso:
            return permiso
        resultados, forma = self.buscar_en_disco(pedido, carpetas)
        self.contexto["busqueda"] = {"pedido": pedido, "resultados": resultados, "leidos": 0,
                                     "carpetas": carpetas}
        self.contexto["ultimo"] = "busqueda"
        aviso = ""
        if forma == "sin_carpetas":
            return self._resultado(error=t("buscar.sin_carpetas"))
        if forma == "simple":
            aviso = t("buscar.sin_indice") + " "
        elif forma == "simple_cortada":
            aviso = t("buscar.sin_indice_cortada") + " "
        if not resultados:
            return self._resultado(respuesta=aviso + t("buscar.nada"), sonido="busqueda_no")
        cuantos = (t("buscar.uno") if len(resultados) == 1 else
                   t("buscar.muchos", n=len(resultados)) if len(resultados) >= ba.MAXIMO else
                   t("buscar.varios", n=len(resultados)))
        return self._resultado(respuesta=f"{aviso}{cuantos} {self._leer_resultados()}", sonido="busqueda_si")

    def buscar_en_disco(self, pedido, carpetas):
        """Se puede reemplazar en las pruebas."""
        from . import buscar_archivos as ba

        return ba.buscar(pedido, carpetas)

    def _leer_resultados(self):
        from . import buscar_archivos as ba

        b = self.contexto.get("busqueda")
        inicio = b["leidos"]
        trozo = b["resultados"][inicio:inicio + ba.LEER_DE_A]
        if not trozo:
            return t("buscar.no_hay_mas")
        frases = [ba.decir_resultado(inicio + i, r, _idioma()) for i, r in enumerate(trozo, 1)]
        b["leidos"] = inicio + len(trozo)
        quedan = len(b["resultados"]) - b["leidos"]
        final = t("buscar.opciones") if quedan else t("buscar.opciones_fin")
        return ". ".join(frases) + ". " + final

    def accion_resultados_mas(self, intencion, confirmado):
        if not self.contexto.get("busqueda"):
            return self._resultado(error=t("buscar.primero_busca"))
        self.contexto["ultimo"] = "busqueda"
        return self._resultado(respuesta=self._leer_resultados())

    def _resultado_numero(self, texto):
        """(Resultado de búsqueda, número) del texto, o (None, número o None)."""
        from . import buscar_archivos as ba

        b = self.contexto.get("busqueda")
        n = ba.numero_de_resultado(texto)
        if not b or not b["resultados"] or n is None:
            return None, n
        if n == -1:
            n = len(b["resultados"])
        if not 1 <= n <= len(b["resultados"]):
            return None, n
        return b["resultados"][n - 1], n

    def accion_resultado_abrir(self, intencion, confirmado):
        from .actuar import abrir_con_sistema

        if not self.contexto.get("busqueda"):
            return self._resultado(error=t("buscar.primero_busca"))
        r, n = self._resultado_numero(intencion.texto)
        if r is None:
            return self._resultado(error=t("buscar.no_existe", n=n if n is not None else "?"))
        self._hacer("abrir", r.ruta, lambda: abrir_con_sistema(r.ruta))
        return self._resultado(confirmacion=t("actuar.abriendo", nombre=r.nombre))

    def accion_resultados_explorador(self, intencion, confirmado):
        from . import buscar_archivos as ba
        from .actuar import abrir_con_sistema

        b = self.contexto.get("busqueda")
        if not b:
            return self._resultado(error=t("buscar.primero_busca"))
        if EN_WINDOWS:
            url = ba.url_explorador(b["pedido"], b["carpetas"])
        else:
            url = b["carpetas"][0] if b["carpetas"] else os.path.expanduser("~")
        self._hacer("explorador", url, lambda: abrir_con_sistema(url))
        return self._resultado(confirmacion=t("buscar.en_explorador"))

    # ================================================================ internet y Wikipedia

    def accion_buscar_internet(self, intencion, confirmado):
        from . import internet

        consulta = intencion.parametro.strip()
        if not consulta:
            return self._resultado(error=t("internet.que_busco"))
        buscador = internet.buscador_pedido(intencion.texto) or self.config.get("internet", "buscador")
        url = internet.direccion(buscador, consulta, _idioma())
        self._hacer("internet", url, lambda: internet.abrir(url))
        return self._resultado(confirmacion=t("internet.buscando", consulta=consulta,
                                              buscador=internet.NOMBRES.get(buscador, buscador)))

    def accion_wikipedia(self, intencion, confirmado):
        from . import diccionario, wikipedia

        tema = wikipedia.limpiar_tema(intencion.parametro)
        if not tema:
            return self._resultado(error=t("wiki.que_busco"))
        idioma = _idioma()
        if self.simular:
            self.anotado.append(("wikipedia", tema))
            return self._resultado(respuesta=t("wiki.prueba", tema=tema))
        try:
            datos = wikipedia.consultar(tema, idioma)
        except wikipedia.SinConexion:
            return self._resultado(error=t("servicio.sin_internet"))
        if datos is None:
            # Una palabra suelta que Wikipedia no tiene: se prueba el diccionario ("qué
            # significa" sigue yendo directo al diccionario, como siempre).
            if idioma == "es" and wikipedia.es_palabra_suelta(tema):
                try:
                    if diccionario.buscar(tema):
                        self.contexto["ultimo"] = None
                        return self._resultado(respuesta=diccionario.responder(tema))
                except diccionario.SinConexion:
                    return self._resultado(error=t("servicio.sin_internet"))
            return self._resultado(respuesta=t("wiki.nada", tema=tema), sonido="busqueda_no")
        self.contexto["wikipedia"] = datos
        self.contexto["ultimo"] = "wikipedia"
        return self._resultado(respuesta=t("wiki.segun", texto=datos["resumen"]) + " " + t("wiki.opciones"))

    def accion_leer_mas(self, intencion, confirmado):
        ultimo = self.contexto.get("ultimo")
        if ultimo == "busqueda":
            return self.accion_resultados_mas(intencion, confirmado)
        if ultimo != "wikipedia" or not self.contexto.get("wikipedia"):
            return self._resultado(error=t("wiki.nada_que_leer"))
        from . import wikipedia

        datos = self.contexto["wikipedia"]
        try:
            if datos["texto"] is None:
                datos["texto"] = wikipedia.texto_completo(datos["titulo"], datos["idioma"])
                datos["leido"] = wikipedia.donde_sigue(datos["texto"], datos["resumen"])
        except wikipedia.SinConexion:
            return self._resultado(error=t("servicio.sin_internet"))
        trozo, datos["leido"] = wikipedia.trozo(datos["texto"], datos["leido"])
        if not trozo:
            return self._resultado(respuesta=t("wiki.fin"))
        return self._resultado(respuesta=trozo)

    def accion_abrir_navegador(self, intencion, confirmado):
        from . import internet

        datos = self.contexto.get("wikipedia")
        if not datos:
            return self._resultado(error=t("wiki.nada_que_abrir"))
        self._hacer("internet", datos["url"], lambda: internet.abrir(datos["url"]))
        return self._resultado(confirmacion=t("wiki.abriendo", titulo=datos["titulo"]))

    # ================================================================ archivo marcado

    def seleccion_explorador(self):
        """Se puede reemplazar en las pruebas."""
        from . import info_archivo

        return info_archivo.seleccion_explorador()

    def _archivo_marcado(self, texto):
        """(ruta, aviso) o (None, Resultado con el error)."""
        r, n = self._resultado_numero(texto)
        if r is not None:
            return r.ruta, ""
        if n is not None and self.contexto.get("busqueda"):
            return None, self._resultado(error=t("buscar.no_existe", n=n if n != -1 else "?"))
        seleccion = self.seleccion_explorador()
        if seleccion is None:
            return None, self._resultado(error=t("archivo.sin_explorador"))
        if not seleccion:
            return None, self._resultado(error=t("archivo.nada_marcado"))
        aviso = t("archivo.varios", n=len(seleccion)) + " " if len(seleccion) > 1 else ""
        return seleccion[0], aviso

    def _con_archivo(self, intencion, funcion):
        ruta, extra = self._archivo_marcado(intencion.texto)
        if ruta is None:
            return extra
        if not os.path.exists(ruta):
            return self._resultado(error=t("archivo.no_existe"))
        try:
            return funcion(ruta, extra)
        except OSError:
            log.exception("No se pudo leer %s", ruta)
            return self._resultado(error=t("archivo.error"))

    def accion_archivo_ruta(self, intencion, confirmado):
        return self._con_archivo(intencion, lambda ruta, aviso: self._resultado(
            respuesta=aviso + t("archivo.ruta", ruta=ruta)))

    def accion_archivo_carpeta(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from pathlib import Path

            carpeta = Path(ruta).parent
            return self._resultado(respuesta=aviso + t("archivo.carpeta", nombre=carpeta.name or str(carpeta),
                                                         ruta=str(carpeta)))
        return self._con_archivo(intencion, hacer)

    def accion_archivo_abrir_carpeta(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from . import info_archivo

            self._hacer("mostrar_en_carpeta", ruta, lambda: info_archivo.mostrar_en_carpeta(ruta))
            return self._resultado(confirmacion=aviso + t("archivo.abriendo_carpeta"))
        return self._con_archivo(intencion, hacer)

    def accion_archivo_tamano(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from . import info_archivo

            n, completo = info_archivo.tamano_bytes(ruta)
            frase = t("archivo.tamano", tamano=info_archivo.decir_tamano(n, _idioma()))
            if not completo:
                frase = t("archivo.tamano_parcial", tamano=info_archivo.decir_tamano(n, _idioma()))
            return self._resultado(respuesta=aviso + frase)
        return self._con_archivo(intencion, hacer)

    def accion_archivo_formato(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from . import info_archivo

            return self._resultado(respuesta=aviso + t("archivo.formato",
                                                         formato=info_archivo.formato(ruta, _idioma())))
        return self._con_archivo(intencion, hacer)

    def accion_archivo_fecha(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from . import buscar_archivos, info_archivo

            fecha = info_archivo.fecha_modificacion(ruta)
            return self._resultado(respuesta=aviso + t("archivo.fecha", fecha=buscar_archivos.decir_fecha(
                fecha, _idioma()), hora=f"{fecha.hour}:{fecha.minute:02d}"))
        return self._con_archivo(intencion, hacer)

    def accion_archivo_copiar_ruta(self, intencion, confirmado):
        def hacer(ruta, aviso):
            from . import info_archivo

            self._hacer("copiar", ruta, lambda: info_archivo.copiar_al_portapapeles(ruta))
            return self._resultado(confirmacion=aviso + t("archivo.copiada"))
        return self._con_archivo(intencion, hacer)

    def accion_donde_instalado(self, intencion, confirmado):
        from pathlib import Path

        from . import info_archivo
        from .actuar import UMBRAL_ABRIR

        nombre = intencion.parametro.strip()
        encontrado = self.buscar(nombre) if nombre else None
        if not encontrado or encontrado[3] < UMBRAL_ABRIR or encontrado[2] == "carpeta_personal" \
                or str(encontrado[0]).startswith("@"):
            return self._resultado(error=t("archivo.programa_no", nombre=nombre))
        destino, bonito = encontrado[0], encontrado[1]
        ruta = info_archivo.ruta_programa(destino)
        if not os.path.exists(ruta):
            return self._resultado(error=t("actuar.no_en_equipo", nombre=bonito))
        p = Path(ruta)
        self.contexto["programa"] = ruta
        bonito = bonito[:1].upper() + bonito[1:]
        return self._resultado(respuesta=t("archivo.instalado", nombre=bonito, carpeta=str(p.parent),
                                             archivo=p.name))

    # ================================================================ redes

    def _sistema(self, funcion, *args):
        """Llama a sistema.py; devuelve (valor, None) o (None, Resultado de error)."""
        from . import sistema

        try:
            return funcion(*args), None
        except sistema.NoDisponible as e:
            log.warning("No disponible: %s", e)
            return None, self._resultado(error=t("sistema.no_disponible"))
        except OSError:
            log.exception("Error del sistema")
            return None, self._resultado(error=t("sistema.no_disponible"))

    def accion_red_actual(self, intencion, confirmado):
        from . import sistema

        red, error = self._sistema(sistema.red_actual)
        if error:
            return error
        partes = []
        if red["wifi"]:
            partes.append(t("red.wifi", red=red["wifi"]["ssid"], senal=red["wifi"].get("senal", 0)))
        if red["cable"]:
            partes.append(t("red.cable"))
        if not partes:
            return self._resultado(respuesta=t("red.ninguna"))
        return self._resultado(respuesta=" ".join(partes))

    def accion_hay_internet(self, intencion, confirmado):
        if self.nucleo.hay_internet():
            return self._resultado(respuesta=t("red.hay_internet"))
        return self._resultado(respuesta=t("red.sin_internet") + " " + self.nucleo.describir_conexion())

    def accion_redes_wifi(self, intencion, confirmado):
        from . import sistema

        redes, error = self._sistema(sistema.redes_cercanas)
        if error:
            return error
        if not redes:
            return self._resultado(respuesta=t("red.no_hay_redes"))
        return self._resultado(respuesta=t("red.redes", n=len(redes), redes=", ".join(redes[:10])))

    def _red_guardada(self, nombre):
        from . import sistema

        guardadas, _ = self._sistema(sistema.redes_guardadas)
        if not guardadas:
            return None
        return sistema._parecido(nombre, guardadas, minimo=0.6)

    def pregunta_conectar_red(self, intencion):
        red = self._red_guardada(intencion.parametro)
        if red is None:
            return None  # la acción abre la configuración de Wi-Fi sin preguntar
        return t("red.pregunta", red=red)

    def accion_conectar_red(self, intencion, confirmado):
        from . import sistema

        red = self._red_guardada(intencion.parametro)
        if red is None:
            self._hacer("config_wifi", "", sistema.abrir_config_wifi)
            return self._resultado(respuesta=t("red.no_guardada", red=intencion.parametro))
        _, error = self._sistema(lambda: self._hacer("conectar_red", red, lambda: sistema.conectar_red(red)))
        if error:
            return self._resultado(error=t("red.no_conecte", red=red))
        return self._resultado(confirmacion=t("red.conectando", red=red), importante=True)

    # ================================================================ Bluetooth

    def accion_bluetooth_estado(self, intencion, confirmado):
        from . import sistema

        encendido, error = self._sistema(sistema.bluetooth_encendido)
        if error:
            return self._resultado(error=t("bt.no_hay"))
        return self._resultado(respuesta=t("bt.encendido" if encendido else "bt.apagado"))

    def accion_bluetooth_encender(self, intencion, confirmado):
        from . import sistema

        _, error = self._sistema(lambda: self._hacer("bluetooth", "on", lambda: sistema.cambiar_bluetooth(True)))
        if error:
            return self._resultado(error=t("bt.no_pude"))
        return self._resultado(confirmacion=t("bt.lo_encendi"))

    def pregunta_bluetooth_apagar(self, intencion):
        return t("bt.pregunta_apagar")

    def accion_bluetooth_apagar(self, intencion, confirmado):
        from . import sistema

        _, error = self._sistema(lambda: self._hacer("bluetooth", "off", lambda: sistema.cambiar_bluetooth(False)))
        if error:
            return self._resultado(error=t("bt.no_pude"))
        return self._resultado(confirmacion=t("bt.lo_apague"), importante=True)

    def accion_bluetooth_dispositivos(self, intencion, confirmado):
        from . import sistema

        lista, error = self._sistema(sistema.bluetooth_conectados)
        if error:
            return self._resultado(error=t("bt.no_hay"))
        if not lista:
            return self._resultado(respuesta=t("bt.ninguno"))
        return self._resultado(respuesta=t("bt.conectados", n=len(lista), lista=", ".join(lista)))

    # ================================================================ sonido

    def accion_sonido_salida(self, intencion, confirmado):
        from . import sistema

        actual, error = self._sistema(sistema.predeterminado, sistema.SALIDA)
        if error or not actual:
            return error or self._resultado(error=t("sistema.no_disponible"))
        return self._resultado(respuesta=t("sonido.salida", nombre=actual[1]))

    def _dispositivo_pedido(self, flujo, nombre):
        from . import sistema

        lista, error = self._sistema(sistema.dispositivos, flujo)
        if error:
            return None, error
        elegido = sistema.elegir(nombre, lista) if nombre.strip() else None
        if elegido is None:
            clave = "sonido.no_encontre" if flujo == sistema.SALIDA else "mic.no_encontre"
            return None, self._resultado(error=t(clave, nombre=nombre, lista=", ".join(n for _, n in lista)))
        return elegido, None

    def pregunta_sonido_cambiar(self, intencion):
        from . import sistema

        elegido, error = self._dispositivo_pedido(sistema.SALIDA, intencion.parametro)
        return None if error else t("sonido.pregunta", nombre=elegido[1])

    def accion_sonido_cambiar(self, intencion, confirmado):
        from . import sistema

        return self._cambiar_dispositivo(sistema.SALIDA, intencion.parametro, "sonido")

    def pregunta_microfono_cambiar(self, intencion):
        from . import sistema

        elegido, error = self._dispositivo_pedido(sistema.ENTRADA, intencion.parametro)
        return None if error else t("mic.pregunta", nombre=elegido[1])

    def accion_microfono_cambiar(self, intencion, confirmado):
        from . import sistema

        return self._cambiar_dispositivo(sistema.ENTRADA, intencion.parametro, "mic")

    def _cambiar_dispositivo(self, flujo, nombre, prefijo):
        """Cambia la salida o el micrófono predeterminado; si no se confirma, vuelve al anterior."""
        from . import sistema

        elegido, error = self._dispositivo_pedido(flujo, nombre)
        if error:
            return error
        anterior, _ = self._sistema(sistema.predeterminado, flujo)
        if anterior and anterior[0] == elegido[0]:
            return self._resultado(respuesta=t(f"{prefijo}.ya_es", nombre=elegido[1]))
        _, error = self._sistema(lambda: self._hacer(f"{prefijo}_cambiar", elegido[1],
                                                     lambda: sistema.cambiar_predeterminado(elegido[0])))
        if error:
            return error

        def volver():
            if anterior:
                self._sistema(lambda: self._hacer(f"{prefijo}_volver", anterior[1],
                                                  lambda: sistema.cambiar_predeterminado(anterior[0])))
            self.nucleo.sonidos.tocar("cancelar")
            self.nucleo.decir(t(f"{prefijo}.volvi", nombre=anterior[1] if anterior else ""))

        def bien():
            self.nucleo.sonidos.tocar("ok")
            self.nucleo.decir(t(f"{prefijo}.listo", nombre=elegido[1]))

        tecla = textos.tecla(self.config.get("teclado", "tecla"))
        self.nucleo.preguntar_con_reversa(t(f"{prefijo}.me_escuchas", nombre=elegido[1], tecla=tecla),
                                          bien, volver, segundos=15)
        return self._resultado()

    def accion_silenciar_sonido(self, intencion, confirmado):
        from . import sistema

        def silenciar():
            threading.Timer(5.0, lambda: self._sistema(sistema.silenciar, sistema.SALIDA, True)).start()

        self._hacer("silenciar", "salida", silenciar)
        return self._resultado(respuesta=t("sonido.silenciando"))

    def accion_activar_sonido(self, intencion, confirmado):
        from . import sistema

        _, error = self._sistema(lambda: self._hacer("activar_sonido", "salida",
                                                     lambda: sistema.silenciar(sistema.SALIDA, False)))
        if error:
            return error
        return self._resultado(confirmacion=t("sonido.activado"), importante=True)

    def accion_volumen_actual(self, intencion, confirmado):
        from . import sistema

        datos, error = self._sistema(sistema.volumen, sistema.SALIDA)
        if error:
            return error
        nivel, mudo = datos
        frase = t("sonido.volumen", nivel=nivel)
        if mudo:
            frase += " " + t("sonido.esta_silenciado")
        return self._resultado(respuesta=frase)

    # ================================================================ micrófonos

    def accion_microfono_actual(self, intencion, confirmado):
        from . import sistema

        propio = self.config.get("microfono", "nombre")
        actual, error = self._sistema(sistema.predeterminado, sistema.ENTRADA)
        if error:
            return error
        nombre = actual[1] if actual else ""
        if propio:
            return self._resultado(respuesta=t("mic.actual_propio", propio=propio, nombre=nombre))
        return self._resultado(respuesta=t("mic.actual", nombre=nombre))

    def accion_microfonos_lista(self, intencion, confirmado):
        from . import sistema

        lista, error = self._sistema(sistema.dispositivos, sistema.ENTRADA)
        if error:
            return error
        if not lista:
            return self._resultado(respuesta=t("mic.ninguno"))
        return self._resultado(respuesta=t("mic.lista", n=len(lista), lista=", ".join(n for _, n in lista)))

    def accion_microfono_silenciar(self, intencion, confirmado):
        from . import atajos, sistema

        _, error = self._sistema(lambda: self._hacer("silenciar", "microfono",
                                                     lambda: sistema.silenciar(sistema.ENTRADA, True)))
        if error:
            return error
        tecla = textos.tecla(self.config.get("teclado", "tecla"))
        consola = atajos.combinacion(self.config, "consola", tecla) or t("actuar.di_consola")
        return self._resultado(respuesta=t("mic.silenciado", consola=consola))

    def accion_microfono_activar(self, intencion, confirmado):
        from . import sistema

        _, error = self._sistema(lambda: self._hacer("activar_microfono", "microfono",
                                                     lambda: sistema.silenciar(sistema.ENTRADA, False)))
        if error:
            return error
        return self._resultado(confirmacion=t("mic.activado"), importante=True)

    def accion_microfono_probar(self, intencion, confirmado):
        """La prueba de micrófono que ya existía en la configuración, ahora también por voz."""
        nombre = self.config.get("microfono", "nombre")

        def probar():
            from . import microfono

            def terminar(resultado):
                self.nucleo.enviar("decir", t(f"mic.prueba_{resultado}"))

            microfono.en_hilo(microfono.prueba_hablada, nombre, al_terminar=terminar)

        self._hacer("probar_microfono", nombre, probar)
        return self._resultado(respuesta=t("mic.prueba_empieza"))

    # ================================================================ configuración avanzada

    def accion_config_avanzada(self, intencion, confirmado):
        self._hacer("config_avanzada", "", self.nucleo.al_abrir_avanzada)
        return self._resultado(confirmacion=t("avanzada.abriendo"))

    def _servicio(self, clave):
        """Resultado de error si la conexión está apagada o solo preparada; si no, None."""
        from .servicios import SERVICIOS

        s = SERVICIOS[clave]
        nombre = t(f"servicio.nombre_{clave}", s.nombre)
        if self.config.get("rendimiento", "liviano"):  # 0.2.10: el modo liviano apaga las conexiones
            return self._resultado(respuesta=t("servicio.liviano", nombre=nombre))
        if not self.config.get("conexiones", f"{clave}_activa"):
            return self._resultado(respuesta=t("servicio.apagada", nombre=nombre))
        if not s.funciona:
            return self._resultado(respuesta=t("servicio.preparada", nombre=nombre))
        if self.simular:
            self.anotado.append(("servicio", clave))
            return self._resultado(respuesta=t("servicio.prueba", nombre=nombre))
        return None

    def _consultar(self, funcion, *args):
        from . import servicios

        try:
            return self._resultado(respuesta=funcion(*args))
        except servicios.SinConexion:
            return self._resultado(error=t("servicio.sin_internet"))
        except servicios.SinDatos:
            return self._resultado(error=t("servicio.sin_datos"))
        except Exception:
            log.exception("Error en un servicio")
            return self._resultado(error=t("servicio.error"))

    def _ciudad(self, intencion, clave):
        from .wikipedia import limpiar_tema

        ciudad = limpiar_tema(intencion.parametro) if intencion.orden.parametro else ""
        return ciudad or self.config.get("conexiones", f"{clave}_ciudad") or \
            self.config.get("conexiones", "clima_ciudad")

    def accion_clima(self, intencion, confirmado):
        from . import servicios

        r = self._servicio("clima")
        if r:
            return r
        ciudad = self._ciudad(intencion, "clima")
        if not ciudad:
            return self._resultado(error=t("servicio.que_ciudad"))
        return self._consultar(servicios.clima, ciudad, _idioma())

    def accion_aire(self, intencion, confirmado):
        from . import servicios

        r = self._servicio("aire")
        if r:
            return r
        ciudad = self._ciudad(intencion, "aire")
        if not ciudad:
            return self._resultado(error=t("servicio.que_ciudad"))
        return self._consultar(servicios.aire, ciudad, _idioma())

    def accion_monedas(self, intencion, confirmado):
        from . import servicios
        from .entender import normalizar

        r = self._servicio("monedas")
        if r:
            return r
        n = normalizar(intencion.texto)
        cuales = [c for c, palabras in (("dolar", ("dolar", "dollar")), ("euro", ("euro",)),
                                         ("uf", ("uf", "unidad de fomento")), ("utm", ("utm",)))
                  if any(p in n.split() or p in n for p in palabras)]
        return self._consultar(servicios.monedas, cuales or None, _idioma())

    def accion_noticias(self, intencion, confirmado):
        from . import servicios

        r = self._servicio("noticias")
        if r:
            return r
        fuentes = self.config.get("conexiones", "noticias_fuentes")
        if not fuentes:
            return self._resultado(error=t("servicio.sin_fuentes"))
        return self._consultar(lambda: t("servicio.noticias") + " " + ". ".join(
            servicios.noticias(fuentes)) + ".")

    def accion_podcasts(self, intencion, confirmado):
        from . import servicios

        r = self._servicio("podcasts")
        if r:
            return r
        fuentes = self.config.get("conexiones", "podcasts_fuentes")
        if not fuentes:
            return self._resultado(error=t("servicio.sin_fuentes"))
        return self._consultar(lambda: " ".join(t("servicio.podcast", nombre=n, episodio=e)
                                                for n, e, _ in servicios.podcasts(fuentes)))

    def accion_radio(self, intencion, confirmado):
        from . import servicios
        from .actuar import abrir_con_sistema

        r = self._servicio("radios")
        if r:
            return r
        nombre = intencion.parametro.strip()
        if not nombre:
            return self._resultado(error=t("servicio.que_radio"))
        try:
            radio, url = servicios.buscar_radio(nombre)
        except servicios.SinConexion:
            return self._resultado(error=t("servicio.sin_internet"))
        except servicios.SinDatos:
            return self._resultado(error=t("servicio.radio_no", nombre=nombre))
        self._hacer("radio", url, lambda: abrir_con_sistema(url))
        return self._resultado(confirmacion=t("servicio.radio", nombre=radio), importante=True)

    def accion_farmacias(self, intencion, confirmado):
        from . import servicios

        r = self._servicio("farmacias")
        if r:
            return r
        comuna = (intencion.parametro.strip() if intencion.orden.parametro else "") or \
            self.config.get("conexiones", "farmacias_comuna")
        if not comuna:
            return self._resultado(error=t("servicio.que_comuna"))

        def frase():
            total, partes = servicios.farmacias(comuna)
            return t("servicio.farmacias", n=total, comuna=comuna, lista="; ".join(partes))
        return self._consultar(frase)

    def _preparada(self, clave):
        r = self._servicio(clave)
        return r or self._resultado(respuesta=t("servicio.preparada", nombre=t(f"servicio.nombre_{clave}")))

    def accion_bolsa(self, intencion, confirmado):
        return self._preparada("bolsa")

    def accion_sismos(self, intencion, confirmado):
        return self._preparada("sismos")

    def accion_transporte(self, intencion, confirmado):
        return self._preparada("transporte")

    def accion_deportes(self, intencion, confirmado):
        return self._preparada("deportes")

    def accion_traductor(self, intencion, confirmado):
        return self._preparada("traductor")

    def accion_correo(self, intencion, confirmado):
        return self._preparada("correo")
