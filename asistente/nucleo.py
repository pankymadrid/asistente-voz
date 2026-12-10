# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Núcleo: une escuchar, entender, actuar y hablar.

Todo pasa por una cola de eventos y se atiende de a uno, en un hilo propio,
para que el teclado y la ventana nunca se congelen.
"""

import datetime
import logging
import queue
import threading
import time

from . import conexion, dictado, entretencion, permiso_sistema, textos
from .actuar import Acciones
from .agenda import Agenda, decir_evento
from .entender import normalizar
from .textos import t

log = logging.getLogger(__name__)

PREGUNTA_VENCE_SEGUNDOS = 120
VECES_CON_INSTRUCCIONES = 3  # las primeras preguntas explican qué teclas usar
INSISTENCIAS_PARA_OFRECER = 3  # recién a la tercera vez ofrece revisar la conexión
REVISAR_CONEXION_CADA = 20  # segundos, mientras haya pedidos esperando internet
REVISAR_AGENDA_CADA = 20    # segundos: avisos de la agenda
AVISOS_ATRASADOS_HORAS = 12  # al iniciar, avisa los eventos que pasaron hace menos de esto
PALABRAS_CONFIRMAR = {"ok", "si", "sí", "confirmar", "enter", "dale", "yes"}
PALABRAS_CANCELAR = {"cancelar", "escape", "no", "cancel"}
PRACTICA_VENCE_SEGUNDOS = 120  # tutorial: "Practicar ahora" espera que digas hola


class Nucleo:
    def __init__(self, config, voz, sonidos, oido, entendedor, simular=False):
        self.config = config
        self.voz = voz
        self.sonidos = sonidos
        self.oido = oido
        self.entendedor = entendedor
        self.acciones = Acciones(self, simular=simular)
        self.detector = None
        self.pendiente = None          # (qué hacer si confirma, hora de la pregunta)
        self._solo_tecla = False       # 0.2.10: la pregunta solo se confirma con la tecla + Enter
        self.al_salir = lambda: None
        self.al_abrir_configuracion = lambda: None
        self.al_abrir_consola = lambda: self.decir(t("nucleo.consola_solo_normal"))
        self.al_preguntar_cerrar = None  # ventana "¿Seguro?"; si no hay, se pregunta con la voz
        self.al_abrir_ayuda = lambda: self.decir(t("nucleo.ayuda_en_config"))
        self.al_abrir_avanzada = lambda: self.decir(t("avanzada.solo_normal"))  # 0.2.6
        self.al_abrir_tutorial = lambda: self.decir(self.texto_tutorial())  # sin ventanas: se dice
        self.al_cerrar_consola = lambda: False  # 0.2.8: True si cerró la consola que estaba al frente
        self.al_listo = lambda: None   # después del saludo (abre el tutorial, si corresponde)
        self.saludo_dicho = threading.Event()
        self.practicando = None        # hora en que empezó la práctica del tutorial
        self.al_practica_lograda = lambda: None
        self.ventana_pregunta = None   # ventana "¿Seguro?" que responde a Control derecho + Enter o Escape
        self.oyentes_decir = []          # funciones que reciben cada frase que se dice
        self.entretencion = entretencion.Entretencion()
        self.agenda = Agenda()
        self.terminado = threading.Event()
        self._preguntas_hechas = 0
        self.hay_internet = conexion.hay_internet
        self.describir_conexion = conexion.describir_conexion
        self.verificar_identidad = permiso_sistema.confirmar  # contraseña del equipo
        self.esperando_internet = []   # pedidos guardados hasta que vuelva la conexión
        self._insistencias = {}        # orden -> cuántas veces se pidió sin internet
        self._vigilando = False
        self._cola = queue.Queue()
        self._hilo = None
        # Dictado en casillas (0.2.6).
        self.foco_editable = dictado.foco_editable
        self.ventana_activa = dictado.ventana_activa
        self.escribir_dictado = dictado.escribir
        self._dictado = None          # ventana donde se empezó a dictar
        self._ultimo_dictado = None   # (ventana, hora, terminó en línea nueva)
        # Resultados y contexto de las órdenes nuevas de 0.2.6 (búsqueda, Wikipedia, archivo).
        self.contexto = {}
        self._reversa = None          # cambio que se deshace solo si no se confirma (sonido, micrófono)
        # Nuevo en 0.2.8.
        from .historial import Historial

        self.historial = Historial()  # últimas 10 acciones ("qué fue lo último que hiciste")
        self._autocorrector = None
        # Nuevo en 0.2.10: bajar el volumen de los demás programas mientras escucha, y ahorro.
        from . import atenuar
        from .conector import Conector

        self.conector = Conector(self)  # interfaz para un módulo futuro (Kuruf Agent); no pesa
        self.atenuador = atenuar.global_(config)
        if hasattr(oido, "al_abrir"):
            oido.al_abrir = self.atenuador.bajar
            oido.al_cerrar = self.atenuador.subir
        self.aplicar_rendimiento()

    # ------------------------------------------------------------ arranque

    def liviano(self):
        """0.2.10: modo liviano para equipos de pocos recursos."""
        return bool(self.config.get("rendimiento", "liviano"))

    def mantener_reconocimiento(self):
        return bool(self.config.get("rendimiento", "mantener_reconocimiento"))

    def aplicar_rendimiento(self):
        """0.2.10: reconocimiento bajo demanda (o siempre cargado) según la configuración.
        Se llama al iniciar y cada vez que se guarda la configuración."""
        oido = self.oido
        if not hasattr(oido, "bajo_demanda"):
            return
        oido.bajo_demanda = not self.mantener_reconocimiento()
        oido.minutos_descarga = 1 if self.liviano() else 5
        if self._hilo is None:
            return  # todavía no arranca: iniciar() decide si cargar el modelo
        if not oido.bajo_demanda and not oido.cargado:
            threading.Thread(target=self._cargar_modelo, daemon=True, name="modelo").start()
        elif oido.bajo_demanda and oido.cargado and not oido.escuchando:
            oido._programar_descarga()

    def iniciar(self, cargar_modelo=True):
        self._hilo = threading.Thread(target=self._bucle, daemon=True, name="nucleo")
        self._hilo.start()
        if cargar_modelo:
            if getattr(self.oido, "bajo_demanda", False):
                self._listo_sin_modelo()
            else:
                threading.Thread(target=self._cargar_modelo, daemon=True, name="modelo").start()
        threading.Thread(target=self._vigilar_agenda, daemon=True, name="agenda").start()
        # 0.2.10: si Kuruf se cerró mientras escuchaba, devuelve el volumen de los programas.
        threading.Thread(target=self.atenuador.recuperar, daemon=True, name="recuperar-volumen").start()

    def _listo_sin_modelo(self):
        """0.2.10: el modelo se carga al hablar; al iniciar solo se revisa que esté instalado."""
        if self.oido.listo:
            self.enviar("listo")
        else:
            log.error("No está el modelo de voz en %s", self.oido.ruta_modelo)
            self.enviar("error_modelo", str(self.oido.ruta_modelo))

    def _cargar_modelo(self):
        try:
            self.oido.cargar()
            if self.oido.listo:  # si se cambió de idioma mientras cargaba, espera el otro modelo
                self.enviar("listo")
        except Exception as e:
            log.exception("No se pudo cargar el modelo")
            self.enviar("error_modelo", str(e))

    def cambiar_idioma(self, idioma):
        """Nuevo en 0.2.4: textos, órdenes y modelo de voz del otro idioma, sin reiniciar."""
        from . import configuracion as cfg

        textos.usar(idioma)
        self.entendedor.archivo = cfg.ordenes_para(idioma)
        self.entendedor._marca = None
        self.entendedor.recargar_si_cambio()
        ruta = cfg.modelo_para(idioma)
        if getattr(self.oido, "ruta_modelo", ruta) != ruta:
            self.oido.ruta_modelo = ruta
            self.oido.modelo = None
            if getattr(self.oido, "bajo_demanda", False):
                self._listo_sin_modelo()  # 0.2.10: el modelo del otro idioma se carga al hablar
            else:
                threading.Thread(target=self._cargar_modelo, daemon=True, name="modelo").start()
        try:
            self.voz.aplicar_config()  # una voz del idioma nuevo
        except Exception:
            log.exception("No se pudo cambiar la voz")

    def detener(self):
        self._cola.put(("fin", None))

    def enviar(self, tipo, dato=None):
        """Agrega un evento a la cola (se puede llamar desde cualquier hilo)."""
        self._cola.put((tipo, dato))

    def _bucle(self):
        while True:
            tipo, dato = self._cola.get()
            if tipo == "fin":
                break
            self.manejar(tipo, dato)

    def manejar(self, tipo, dato=None):
        try:
            if tipo == "listo":
                if not self.saludo_dicho.is_set():
                    self.decir(self.saludo_inicial())
                    self.saludo_dicho.set()
                    self.al_listo()
                else:  # se volvió a cargar el modelo al cambiar de idioma
                    self.decir(t("nucleo.idioma_listo"))
            elif tipo == "error_modelo":
                self.sonidos.tocar("error")
                self.decir(t("nucleo.error_modelo"))
                self.saludo_dicho.set()
            elif tipo == "tecla":
                self._tecla(dato)
            elif tipo == "texto":
                self.procesar_texto(dato)
            elif tipo == "escrito":  # desde la consola
                self.procesar_escrito(dato)
            elif tipo == "decir":
                self.decir(dato)
            elif tipo == "internet_volvio":
                self._internet_volvio()
            elif tipo == "aviso_agenda":
                self._avisar_evento(dato)
            elif tipo == "practicar":
                self.empezar_practica()
            elif tipo == "reversa":
                self._vencer_reversa(dato)
            elif tipo == "sonido_y_decir":  # 0.2.8
                sonido, frase = dato
                self.sonidos.tocar(sonido)
                self.decir(frase)
            elif tipo == "preguntar":  # 0.2.8: (frase, qué hacer si dice que sí)
                frase, al_confirmar = dato
                self._preguntar(frase, al_confirmar)
            elif tipo == "salir_para_actualizar":
                self.voz.esperar(5)
                self.salir()
        except Exception:
            log.exception("Error atendiendo %s", tipo)
            self.sonidos.tocar("error")
            self.decir(t("nucleo.error"))

    # ------------------------------------------------------------ hablar

    def decir(self, texto, recordar=True):
        self.voz.decir(texto, recordar)
        for oyente in list(self.oyentes_decir):  # por ejemplo, la consola muestra las respuestas
            try:
                oyente(texto)
            except Exception:
                log.exception("Error avisando lo dicho")

    def saludo(self, frase):
        """Agrega el nombre de la persona si el equipo es personal y lo dio."""
        nombre = ""
        if self.config.get("perfil", "tipo_equipo") == "personal":
            nombre = self.config.get("perfil", "nombre")
        return f"{frase.rstrip('.')}, {nombre}." if nombre else frase

    def saludo_inicial(self):
        """Al iniciar: "Buenas tardes, Panky. Kuruf listo." (o sin saludo, si se apagó)."""
        if not self.config.get("general", "saludo"):
            return self.saludo(t("nucleo.listo"))
        hola = entretencion.saludo_segun_hora()
        if textos.actual() != "es":
            hola = t({"Buenos días": "saludo.manana", "Buenas tardes": "saludo.tarde"}.get(hola, "saludo.noche"))
        return self.saludo(hola + ".") + " " + t("nucleo.listo")

    def despedida(self):
        """Frase al cerrar: una despedida al azar, o "Hasta luego." si se desactivaron."""
        if self.config.get("general", "despedidas") and textos.actual() == "es":
            return entretencion.despedida()
        return t("nucleo.hasta_luego")

    def nombre_tecla(self):
        return textos.tecla(self.config.get("teclado", "tecla"))

    def texto_tutorial(self):
        from . import tutorial

        return tutorial.texto_completo(self.config)

    def empezar_practica(self):
        """Tutorial, botón "Practicar ahora": espera que la persona diga hola."""
        self.practicando = time.time()
        tecla = self.nombre_tecla()
        self.decir(t("tutorial.practica", tecla=tecla))

    def _revisar_practica(self, texto):
        """Si se está practicando, revisa si dijo hola. True si ya respondió."""
        if self.practicando is None:
            return False
        if time.time() - self.practicando > PRACTICA_VENCE_SEGUNDOS:
            self.practicando = None
            return False
        palabras = normalizar(texto).split()
        if any(p in ("hola", "hello", "hi", "ola") for p in palabras):
            self.practicando = None
            self.sonidos.tocar("ok")
            self.decir(t("tutorial.felicitaciones"))
            self.al_practica_lograda()
        else:
            self.sonidos.tocar("error")
            self.decir(t("tutorial.otra_vez", texto=texto or "nada"))
        return True

    # ------------------------------------------------------------ teclas

    def _tecla(self, accion):
        log.info("TECLA: %s", accion)
        if accion == "callar":
            self.voz.callar()
        elif accion == "empezar":
            self._empezar_escucha()
        elif accion == "terminar":
            self._terminar_escucha()
        elif accion == "abortar":
            if self.oido.escuchando:
                self.oido.cancelar()
                self.sonidos.tocar("cancelar")
        elif accion == "confirmar":
            self.confirmar()
        elif accion == "cancelar":
            self.cancelar()
        elif accion == "cerrar":
            self.decir(self.despedida())
            self.salir()
        elif accion == "atajo_titulo":
            self.decir(self.acciones.titulo_con_programa())  # programa y título (0.2.4)
        elif accion == "atajo_tutorial":
            self.voz.callar()
            self.al_abrir_tutorial()
        elif accion == "atajo_consola":
            self.voz.callar()
            self.al_abrir_consola()
        elif accion == "atajo_configuracion":
            self.voz.callar()
            self.al_abrir_configuracion()
        elif accion == "dictar_empezar":
            self._dictar_empezar()
        elif accion == "dictar_terminar":
            self._dictar_terminar()
        elif accion == "dictar_cancelar":
            if self._dictado is not None:
                self._dictado = None
                self.oido.cancelar()
                self.sonidos.tocar("cancelar")
        elif accion == "atajo_recomendaciones":
            self.decir(self.acciones.recomendaciones())
        elif accion == "atajo_ultimo":
            self.voz.callar()
            self.decir_ultimo()
        elif accion in ("atajo_microfono", "atajo_microfono_anterior"):  # 0.2.9
            self.voz.callar()
            self.cambio_rapido().microfono(-1 if accion.endswith("_anterior") else 1)
        elif accion in ("atajo_salida", "atajo_salida_anterior"):  # 0.2.9
            self.voz.callar()
            self.cambio_rapido().salida(-1 if accion.endswith("_anterior") else 1)
        elif accion == "atajo_leer_dictado":
            self.voz.callar()
            self.leer_ultimo_dictado()
        elif accion == "atajo_cerrar":
            if self.al_cerrar_consola():
                return  # la consola estaba al frente: Control derecho + Escape la cierra
            if self.ventana_pregunta is not None:
                self.ventana_pregunta(False)  # hay una ventana preguntando: es "no"
            elif self.pendiente is not None:
                self.cancelar()  # hay algo esperando: solo se cancela
            elif self.al_preguntar_cerrar is not None:
                self.voz.callar()
                self.al_preguntar_cerrar()
            else:
                self._preguntar(t("cerrar.pregunta"), self.cerrar_con_despedida)

    def cambio_rapido(self):
        """0.2.9: Control derecho + M y Control derecho + F9 (ver cambio_rapido.py)."""
        if getattr(self, "_cambio_rapido", None) is None:
            from .cambio_rapido import CambioRapido

            self._cambio_rapido = CambioRapido(self)
        return self._cambio_rapido

    def cerrar_con_despedida(self):
        self.decir(self.despedida())
        self.salir()

    def _empezar_escucha(self):
        self.voz.callar()
        if not self.oido.listo:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.preparando_voz"))
            return
        if not self._abrir_oido():
            return
        self.sonidos.tocar("empezar")

    def _abrir_oido(self):
        """Abre el micrófono elegido. 0.2.8: si falla, prueba el predeterminado de Windows
        y lo dice, en vez de quedarse sin escuchar. Devuelve True si quedó escuchando."""
        nombre = self.config.get("microfono", "nombre")
        try:
            self.oido.empezar(nombre)
            return True
        except Exception:
            log.exception("No se pudo abrir el micrófono %r", nombre)
        if nombre:
            try:
                self.oido.empezar("")
                self.decir(t("nucleo.mic_predeterminado"), recordar=False)
                return True
            except Exception:
                log.exception("Tampoco se pudo abrir el micrófono predeterminado")
        self.sonidos.tocar("error")
        self.decir(t("nucleo.sin_microfono"))
        return False

    def _terminar_escucha(self):
        if not self.oido.escuchando:
            return
        texto = self.oido.terminar()
        self.sonidos.tocar("terminar")
        if not texto and self._fallo_el_modelo():
            return
        self.procesar_texto(texto)

    def _fallo_el_modelo(self):
        """0.2.10: si el modelo de voz no se pudo cargar al hablar, lo dice (una vez por intento)."""
        error = getattr(self.oido, "error_carga", None)
        if not error:
            return False
        self.oido.error_carga = None  # el próximo intento vuelve a probar
        self.sonidos.tocar("error")
        self.decir(t("nucleo.error_modelo"))
        return True

    # ------------------------------------------------------------ dictado (0.2.6)

    def _dictar_empezar(self):
        """Control derecho + Barra espaciadora: si el foco está en una casilla de texto, escucha."""
        self.voz.callar()
        self._dictado = None
        if self.foco_editable() is False:
            self.sonidos.tocar("error")
            self.decir(t("dictado.no_se_puede"))
            return
        if not self.oido.listo:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.preparando_voz"))
            return
        if self.oido.escuchando:
            self.oido.cancelar()
        if not self._abrir_oido():
            return
        self._dictado = self.ventana_activa()
        self.sonidos.tocar("empezar")

    def _dictar_terminar(self):
        if self._dictado is None and not self.oido.escuchando:
            return
        ventana, self._dictado = self._dictado, None
        texto = self.oido.terminar()
        self.sonidos.tocar("terminar")
        if not texto and self._fallo_el_modelo():
            return
        self.dictar(texto, ventana)

    def dictar(self, texto, ventana=None):
        """Convierte lo dictado (punto, coma, nueva línea...) y lo escribe, confirmando antes
        salvo que en la configuración se eligió escribir sin confirmar."""
        piezas = dictado.convertir(texto, textos.actual())
        if not piezas:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.no_escuche"))
            return
        ultimo = self._ultimo_dictado
        if (piezas[0][0] == "texto" and ultimo and ventana and ultimo[0] == ventana
                and time.time() - ultimo[1] < 600 and not ultimo[2]):
            piezas[0] = ("texto", " " + piezas[0][1])  # sigue la frase anterior: separa con un espacio
        descripcion = dictado.describir(piezas, textos.actual())

        def escribir():
            if ventana and self.ventana_activa() != ventana:
                self.sonidos.tocar("error")
                self.decir(t("dictado.ventana_cambio"))
                return
            self.acciones._hacer("dictado", descripcion, lambda: self.escribir_dictado(piezas))
            self.ultimo_dictado_texto = descripcion
            self.historial.anotar(t("ultimo.escribi", texto=descripcion, programa=self._programa_activo()))
            fin = piezas[-1][1] if piezas[-1][0] == "texto" else ""
            self._ultimo_dictado = (ventana, time.time(), fin.endswith("\n"))
            self.sonidos.tocar("dictado")  # 0.2.8: sonido propio del dictado
            if self.config.get("ordenes", "confirmacion") in ("frase", "ambos", "mixta"):
                self.decir(t("dictado.escrito"))

        if self.config.get("dictado", "sin_confirmar"):
            escribir()
        else:
            self._preguntar(t("dictado.pregunta", texto=descripcion), escribir)

    # ------------------------------------------------------------ órdenes

    def procesar_escrito(self, linea):
        """Lo que se escribe en la consola o en el modo texto: "sí" y "no" responden
        la pregunta que esté esperando; lo demás es una orden."""
        linea = (linea or "").replace("﻿", "").strip()
        respuesta = linea.lower().strip(".!¡ ")
        if self.pendiente is not None and respuesta in PALABRAS_CONFIRMAR and self._solo_tecla:
            # 0.2.10: un botón delicado (pagar, borrar, enviar...) solo se confirma con la tecla.
            self.decir(t("dialogo.solo_tecla", tecla=self.nombre_tecla()))
        elif self.pendiente is not None and respuesta in PALABRAS_CONFIRMAR:
            self.confirmar()
        elif self.pendiente is not None and respuesta in PALABRAS_CANCELAR:
            self.cancelar()
        else:
            self.procesar_texto(linea, escrito=True)

    def procesar_texto(self, texto, escrito=False):
        habia_pregunta = self.pendiente  # 0.2.10: ver _es_respuesta_a_kuruf
        self._quitar_pendiente()
        texto = (texto or "").replace("﻿", "").strip()
        log.info("ESCRIBIÓ: %r" if escrito else "ESCUCHÓ: %r", texto)
        if self._revisar_practica(texto):
            return
        if not texto:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.no_escuche"))
            self.historial.anotar(t("ultimo.no_escuche"))
            return
        if escrito:  # 0.2.8: lo escrito se entiende aunque tenga errores pequeños
            intencion, corregido = self.entendedor.entender_escrito(texto)
            if corregido:
                log.info("Entendí %r como %r", texto, corregido)
        else:
            intencion = self.entendedor.entender(texto)
        if intencion is None:
            if self.conector.ayudar(texto):  # 0.2.10: un módulo conectado (Kuruf Agent) se hace cargo
                return
            sugerencia = self.entendedor.sugerir(texto)
            if sugerencia:
                self._sugerir(texto, sugerencia)
            else:
                self.sonidos.tocar("error")
                dudosa = self.palabra_dudosa(texto) if escrito else None
                if dudosa:
                    self.decir(t("nucleo.palabra_dudosa", texto=texto, palabra=dudosa))
                else:
                    self.decir(t("nucleo.no_conozco", texto=texto))
                self.historial.anotar(t("ultimo.no_entendi", texto=texto))
            return
        if habia_pregunta is not None and intencion.orden.accion.startswith("dialogo_"):
            # 0.2.10: Kuruf estaba preguntando algo y la persona dijo "sí", "no" o "acepta":
            # es la respuesta a Kuruf, no un botón de la ventana. La pregunta sigue esperando.
            self.pendiente = habia_pregunta
            if self.detector is not None:
                self.detector.esperando_confirmacion = True
            self.decir(t("dialogo.responde_a_kuruf", tecla=self.nombre_tecla()))
            return
        self.ejecutar(intencion)

    def ejecutar_resultado(self, r):
        """0.2.10: dice el resultado de algo hecho fuera de ejecutar() (después de confirmar)."""
        if r.error:
            self.sonidos.tocar("error")
            self.decir(r.error)
            return
        if r.respuesta:
            self.decir(r.respuesta)
        if r.confirmacion:
            self._avisar_hecho(r.confirmacion, r.importante)

    def palabra_dudosa(self, texto):
        """0.2.8: la palabra que parece mal escrita, para avisarla (o None)."""
        try:
            return self.autocorrector().palabra_dudosa(texto)
        except Exception:
            log.exception("No se pudo revisar la palabra")
            return None

    def autocorrector(self):
        """El autocorrector de la consola (se prepara la primera vez que se usa)."""
        if self._autocorrector is None:
            from . import configuracion as cfg
            from .autocorrector import Autocorrector

            self._autocorrector = Autocorrector(
                textos.actual(), vocabulario=lambda: self.entendedor.vocabulario() + self._programas(),
                carpeta=cfg.carpeta_datos())
            self._autocorrector.preparar()
        return self._autocorrector

    def _programas(self):
        try:
            return [nombre for _, nombre in self.acciones.programas().values()]
        except Exception:
            log.exception("No se pudieron leer los programas")
            return []

    def _sugerir(self, texto, sugerencia):
        self._preguntar(t("nucleo.quisiste_decir", texto=texto, sugerencia=sugerencia),
                        lambda: self.procesar_texto(sugerencia))

    def ejecutar(self, intencion, confirmado=False, autorizado=False):
        orden = intencion.orden
        log.info("ORDEN: %s (nivel %d) dato=%r", orden.clave, orden.nivel, intencion.parametro)
        if orden.nivel >= 4:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.delicada"))
            return
        if orden.internet and not self.acciones.puede_sin_internet(orden):
            if not self.hay_internet():
                self._sin_internet(intencion)
                return
            self._insistencias.pop(orden.clave, None)
        if orden.nivel == 3 and not confirmado:
            preguntar = getattr(self.acciones, "pregunta_" + orden.accion, None)
            frase = preguntar(intencion) if preguntar else f"¿Hago esto: {intencion.texto}?"
            if frase is not None:  # None: no hay nada que preguntar (la acción avisará el error)
                self._preguntar(frase, lambda: self.ejecutar(intencion, True))
                return
            confirmado = True

        r = self.acciones.ejecutar(intencion, confirmado, autorizado)
        self._anotar_historial(intencion, r)
        if r.permiso and not autorizado:
            self.pedir_permiso(r.permiso, lambda: self.ejecutar(intencion, confirmado, True))
            return
        if r.sugerencia:
            self._sugerir(intencion.texto, r.sugerencia)
            return
        if r.preguntar and not confirmado:
            self._preguntar(r.preguntar, r.al_confirmar or (lambda: self.ejecutar(intencion, True)))
            return
        if r.error:
            self.sonidos.tocar("error")
            self.decir(r.error)
            return
        if r.sonido:
            self.sonidos.tocar(r.sonido)
        if r.respuesta:
            self.decir(r.respuesta, recordar=orden.accion != "repite")
        if r.confirmacion:
            self._avisar_hecho(r.confirmacion, r.importante or orden.importante or orden.nivel >= 3)
        if r.salir:
            self.salir()

    # ------------------------------------------------------------ 0.2.8: lo último

    NO_ANOTAR = {"ultimo", "repite", "ayuda", "recomendaciones"}

    def _anotar_historial(self, intencion, r):
        """Anota la orden y su resultado para "qué fue lo último que hiciste"."""
        try:
            orden = intencion.orden
            if orden.accion in self.NO_ANOTAR or r.permiso or r.sugerencia or r.preguntar:
                return
            if r.error:
                texto = t("ultimo.error", orden=intencion.texto, resultado=r.error)
            elif orden.accion == "abrir" and r.confirmacion:
                texto = t("ultimo.abri", nombre=self.contexto.pop("ultimo_abierto", intencion.parametro))
            else:
                resultado = r.confirmacion or r.respuesta or t("ultimo.hecho")
                if len(resultado) > 160:
                    resultado = resultado[:157].rsplit(" ", 1)[0] + "..."
                texto = t("ultimo.orden", orden=intencion.texto, resultado=resultado)
            self.historial.anotar(texto)
        except Exception:
            log.exception("No se pudo anotar en el historial")

    def decir_ultimo(self):
        """Control derecho + U, o "qué fue lo último que hiciste"."""
        r = self.historial.siguiente()
        if r is None:
            self.decir(t("ultimo.nada"), recordar=False)
            return
        numero, texto = r
        if texto is None:
            self.decir(t("ultimo.no_hay_mas"), recordar=False)
        elif numero == 1:
            self.decir(texto, recordar=False)
        else:
            self.decir(t("ultimo.anterior", n=numero, texto=texto), recordar=False)

    def leer_ultimo_dictado(self):
        """Control derecho + L, solo sin lector de pantalla: lee lo último que se dictó."""
        texto = getattr(self, "ultimo_dictado_texto", "")
        self.decir(t("dictado.ultimo", texto=texto) if texto else t("dictado.nada"), recordar=False)

    def _programa_activo(self):
        try:
            from . import lectura

            return lectura.donde()[0] or ""
        except Exception:
            return ""

    def _avisar_hecho(self, frase, importante):
        modo = self.config.get("ordenes", "confirmacion")
        sonido = modo in ("sonido", "ambos") or (modo == "mixta" and not importante)
        habla = modo in ("frase", "ambos") or (modo == "mixta" and importante)
        if sonido:
            self.sonidos.tocar("importante" if importante else "ok")
        if habla:
            self.decir(frase)

    # ------------------------------------------------------------ sin internet

    def _sin_internet(self, intencion):
        """Avisa, guarda el pedido para cuando vuelva la conexión y, recién a la
        tercera insistencia, ofrece revisar la conexión del equipo."""
        clave = intencion.orden.clave
        veces = self._insistencias.get(clave, 0) + 1
        self._insistencias[clave] = veces
        if not any(i.orden.clave == clave and i.parametro == intencion.parametro
                   for i in self.esperando_internet):
            self.esperando_internet.append(intencion)
        self._vigilar_conexion()
        frase = "No hay conexión a internet. Lo haré cuando vuelva la conexión."
        if veces >= INSISTENCIAS_PARA_OFRECER:
            self._insistencias[clave] = 0
            self._preguntar(frase + " ¿Quieres que revise la conexión del equipo: "
                            "Wi-Fi, cable y modo avión?", self._comprobar_conexion)
        else:
            self.sonidos.tocar("sin_internet")
            self.decir(frase)

    def _comprobar_conexion(self):
        self.decir(self.describir_conexion())

    def _vigilar_conexion(self):
        if self._vigilando:
            return
        self._vigilando = True

        def vigilar():
            while self.esperando_internet and not self.terminado.is_set():
                time.sleep(REVISAR_CONEXION_CADA)
                if self.hay_internet():
                    if self._hilo is not None:
                        self.enviar("internet_volvio")
                    else:  # modo texto: no hay cola de eventos
                        self.manejar("internet_volvio")
                    break
            self._vigilando = False

        threading.Thread(target=vigilar, daemon=True, name="vigilar-internet").start()

    def _internet_volvio(self):
        pedidos, self.esperando_internet = self.esperando_internet, []
        self._insistencias.clear()
        for intencion in pedidos:
            log.info("Volvió internet: hago %s", intencion.orden.clave)
            self.ejecutar(intencion)

    # ------------------------------------------------------------ agenda

    def _vigilar_agenda(self):
        """Avisa con sonido y voz cuando llega la hora de un evento (o los minutos antes
        que se eligieron en la configuración)."""
        primera = True
        while not self.terminado.is_set():
            try:
                self.revisar_agenda(primera)
            except Exception:
                log.exception("Error revisando la agenda")
            primera = False
            self.terminado.wait(REVISAR_AGENDA_CADA)

    def revisar_agenda(self, al_iniciar=False, ahora=None):
        self.agenda.cargar_si_cambio()  # por si se cambió desde la configuración o un archivo .ics
        anticipo = int(self.config.get("agenda", "aviso_minutos"))
        ahora = ahora or datetime.datetime.now()
        for e in self.agenda.pendientes_de_aviso(ahora + datetime.timedelta(minutes=anticipo)):
            self.agenda.marcar_avisado(e)
            if ahora - e.inicio > datetime.timedelta(hours=AVISOS_ATRASADOS_HORAS):
                continue  # muy antiguo: no se avisa
            dato = (e, al_iniciar and e.inicio < ahora)
            if self._hilo is not None:
                self.enviar("aviso_agenda", dato)
            else:
                self.manejar("aviso_agenda", dato)

    def _avisar_evento(self, dato):
        evento, atrasado = dato
        self.sonidos.tocar("agenda")
        inicio = "Recordatorio que pasó mientras estaba cerrado" if atrasado else "Recordatorio"
        self.decir(f"{inicio}: {decir_evento(evento)}.")

    # ------------------------------------------------------------ permisos

    def pedir_permiso(self, motivo, al_confirmar):
        """Pide la contraseña del equipo (la revisa el sistema) y, si se da, sigue."""
        self.sonidos.tocar("pregunta")
        self.decir(f"{motivo} Confírmalo con la contraseña del equipo.")
        r = self.verificar_identidad(motivo)
        log.info("PERMISO: %s", r)  # solo el resultado: nunca la contraseña
        if r == permiso_sistema.OK:
            al_confirmar()
        elif r == permiso_sistema.SIN_CONTRASENA:
            tecla = self.nombre_tecla()
            self._preguntar(f"Tu cuenta no tiene contraseña. Para confirmar, aprieta {tecla} "
                            f"más Enter; para cancelar, {tecla} más Escape.",
                            al_confirmar, instrucciones=False)
        elif r == permiso_sistema.CANCELADO:
            self.sonidos.tocar("cancelar")
            self.decir("No se dio el permiso.")
        elif r == permiso_sistema.INCORRECTA:
            self.sonidos.tocar("error")
            self.decir("No se pudo confirmar que eres tú. No se dio el permiso. "
                       "Si usaste el PIN, prueba con la contraseña de la cuenta.")
        else:
            self.sonidos.tocar("error")
            self.decir("No pude abrir la ventana de contraseña del sistema. No se dio el permiso.")

    # ------------------------------------------------------------ preguntas

    def preguntar_con_reversa(self, frase, al_confirmar, al_vencer, segundos=15):
        """Nuevo en 0.2.6: pregunta "¿me escuchas?" después de un cambio que podría dejar a la
        persona sin oír (otra salida de sonido) o sin ser oída (otro micrófono). Si no confirma
        con la tecla + Enter antes de 'segundos', o cancela, se deshace el cambio."""
        token = object()
        self._reversa = {"token": token, "al_vencer": al_vencer}

        def confirmar():
            self._reversa = None
            al_confirmar()

        self._preguntar(frase, confirmar, instrucciones=False)

        def vencer():
            if self._hilo is not None:
                self.enviar("reversa", token)
            else:
                self.manejar("reversa", token)

        temporizador = threading.Timer(segundos, vencer)
        temporizador.daemon = True
        temporizador.start()
        return token

    def _vencer_reversa(self, token):
        r = self._reversa
        if r is None or r["token"] is not token:
            return  # ya se confirmó o se deshizo
        self._reversa = None
        if self.pendiente is not None:
            self._quitar_pendiente()
        try:
            r["al_vencer"]()
        except Exception:
            log.exception("No se pudo deshacer el cambio")

    def _preguntar(self, frase, al_confirmar, instrucciones=True, solo_tecla=False):
        self.pendiente = (al_confirmar, time.time())
        self._solo_tecla = solo_tecla  # 0.2.10: solo se confirma con la tecla + Enter
        if self.detector is not None:
            self.detector.esperando_confirmacion = True
        self._preguntas_hechas += 1
        if instrucciones and self._preguntas_hechas <= VECES_CON_INSTRUCCIONES:
            tecla = self.nombre_tecla()
            frase += " " + t("nucleo.instrucciones", tecla=tecla)
        self.sonidos.tocar("pregunta")
        self.decir(frase)

    def _quitar_pendiente(self):
        self.pendiente = None
        self._solo_tecla = False
        if self.detector is not None:
            self.detector.esperando_confirmacion = False

    def confirmar(self):
        if self.ventana_pregunta is not None:
            self.ventana_pregunta(True)
            return
        if self.pendiente is None:
            return
        accion, hora = self.pendiente
        self._quitar_pendiente()
        if time.time() - hora > PREGUNTA_VENCE_SEGUNDOS:
            self.sonidos.tocar("error")
            self.decir(t("nucleo.vencida"))
            return
        self.voz.callar()
        accion()

    def cancelar(self):
        if self.ventana_pregunta is not None:
            self.ventana_pregunta(False)
            return
        if self.pendiente is None:
            return
        self._quitar_pendiente()
        self.voz.callar()
        if self._reversa is not None:  # cancelar un cambio de sonido o micrófono lo deshace
            self._vencer_reversa(self._reversa["token"])
            return
        modo = self.config.get("ordenes", "confirmacion")
        if modo in ("sonido", "mixta", "ambos"):
            self.sonidos.tocar("cancelar")
        if modo in ("frase", "ambos"):
            self.decir(t("nucleo.cancelado"))

    def salir(self):
        self.terminado.set()
        self.al_salir()
