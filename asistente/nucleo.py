# Asistente de voz accesible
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

from . import conexion, entretencion, permiso_sistema
from .actuar import Acciones
from .agenda import Agenda, decir_evento
from .configuracion import TECLAS

log = logging.getLogger(__name__)

PREGUNTA_VENCE_SEGUNDOS = 120
VECES_CON_INSTRUCCIONES = 3  # las primeras preguntas explican qué teclas usar
INSISTENCIAS_PARA_OFRECER = 3  # recién a la tercera vez ofrece revisar la conexión
REVISAR_CONEXION_CADA = 20  # segundos, mientras haya pedidos esperando internet
REVISAR_AGENDA_CADA = 20    # segundos: avisos de la agenda
AVISOS_ATRASADOS_HORAS = 12  # al iniciar, avisa los eventos que pasaron hace menos de esto
PALABRAS_CONFIRMAR = {"ok", "si", "sí", "confirmar", "enter", "dale"}
PALABRAS_CANCELAR = {"cancelar", "escape", "no"}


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
        self.al_salir = lambda: None
        self.al_abrir_configuracion = lambda: None
        self.al_abrir_consola = lambda: self.decir("La consola solo está en el modo normal.")
        self.al_preguntar_cerrar = None  # ventana "¿Seguro?"; si no hay, se pregunta con la voz
        self.al_abrir_ayuda = lambda: self.decir("Ayuda y contacto está en la configuración.")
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

    # ------------------------------------------------------------ arranque

    def iniciar(self, cargar_modelo=True):
        self._hilo = threading.Thread(target=self._bucle, daemon=True, name="nucleo")
        self._hilo.start()
        if cargar_modelo:
            threading.Thread(target=self._cargar_modelo, daemon=True, name="modelo").start()
        threading.Thread(target=self._vigilar_agenda, daemon=True, name="agenda").start()

    def _cargar_modelo(self):
        try:
            self.oido.cargar()
            self.enviar("listo")
        except Exception as e:
            log.exception("No se pudo cargar el modelo")
            self.enviar("error_modelo", str(e))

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
                self.decir(self.saludo_inicial())
            elif tipo == "error_modelo":
                self.sonidos.tocar("error")
                self.decir("No pude cargar el reconocimiento de voz. Revisa la carpeta modelos.")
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
        except Exception:
            log.exception("Error atendiendo %s", tipo)
            self.sonidos.tocar("error")
            self.decir("Ocurrió un error. Quedó anotado en el registro.")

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
        """Al iniciar: "Buenas tardes, Panky. Asistente listo." (o sin saludo, si se apagó)."""
        if not self.config.get("general", "saludo"):
            return self.saludo("Asistente listo.")
        return self.saludo(entretencion.saludo_segun_hora() + ".") + " Asistente listo."

    def despedida(self):
        """Frase al cerrar: una despedida al azar, o "Hasta luego." si se desactivaron."""
        if self.config.get("general", "despedidas"):
            return entretencion.despedida()
        return "Hasta luego."

    def nombre_tecla(self):
        return TECLAS[self.config.get("teclado", "tecla")]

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
            r = self.acciones.accion_titulo(None, False)
            self.decir(r.respuesta or r.error)
        elif accion == "atajo_consola":
            self.voz.callar()
            self.al_abrir_consola()
        elif accion == "atajo_configuracion":
            self.voz.callar()
            self.al_abrir_configuracion()
        elif accion == "atajo_recomendaciones":
            self.decir(self.acciones.recomendaciones())
        elif accion == "atajo_cerrar":
            if self.pendiente is not None:
                self.cancelar()  # hay algo esperando: solo se cancela
            elif self.al_preguntar_cerrar is not None:
                self.voz.callar()
                self.al_preguntar_cerrar()
            else:
                self._preguntar("¿Seguro que quieres cerrar el asistente?", self.cerrar_con_despedida)

    def cerrar_con_despedida(self):
        self.decir(self.despedida())
        self.salir()

    def _empezar_escucha(self):
        self.voz.callar()
        if not self.oido.listo:
            self.sonidos.tocar("error")
            self.decir("Todavía estoy preparando el reconocimiento de voz.")
            return
        try:
            self.oido.empezar(self.config.get("microfono", "nombre"))
        except Exception:
            log.exception("No se pudo abrir el micrófono")
            self.sonidos.tocar("error")
            self.decir("No pude usar el micrófono.")
            return
        self.sonidos.tocar("empezar")

    def _terminar_escucha(self):
        if not self.oido.escuchando:
            return
        texto = self.oido.terminar()
        self.sonidos.tocar("terminar")
        self.procesar_texto(texto)

    # ------------------------------------------------------------ órdenes

    def procesar_escrito(self, linea):
        """Lo que se escribe en la consola o en el modo texto: "sí" y "no" responden
        la pregunta que esté esperando; lo demás es una orden."""
        linea = (linea or "").replace("﻿", "").strip()
        respuesta = linea.lower().strip(".!¡ ")
        if self.pendiente is not None and respuesta in PALABRAS_CONFIRMAR:
            self.confirmar()
        elif self.pendiente is not None and respuesta in PALABRAS_CANCELAR:
            self.cancelar()
        else:
            self.procesar_texto(linea)

    def procesar_texto(self, texto):
        self._quitar_pendiente()
        texto = (texto or "").replace("﻿", "").strip()
        log.info("ESCUCHÓ: %r", texto)
        if not texto:
            self.sonidos.tocar("error")
            self.decir("No escuché nada.")
            return
        intencion = self.entendedor.entender(texto)
        if intencion is None:
            sugerencia = self.entendedor.sugerir(texto)
            if sugerencia:
                self._sugerir(texto, sugerencia)
            else:
                self.sonidos.tocar("error")
                self.decir(f"Escuché: {texto}. No conozco esa orden.")
            return
        self.ejecutar(intencion)

    def _sugerir(self, texto, sugerencia):
        self._preguntar(f"Escuché: {texto}. ¿Quisiste decir: {sugerencia}?",
                        lambda: self.procesar_texto(sugerencia))

    def ejecutar(self, intencion, confirmado=False, autorizado=False):
        orden = intencion.orden
        log.info("ORDEN: %s (nivel %d) dato=%r", orden.clave, orden.nivel, intencion.parametro)
        if orden.nivel >= 4:
            self.sonidos.tocar("error")
            self.decir("Esa orden es delicada y todavía no está permitida.")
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
        if r.respuesta:
            self.decir(r.respuesta, recordar=orden.accion != "repite")
        if r.confirmacion:
            self._avisar_hecho(r.confirmacion, r.importante or orden.importante or orden.nivel >= 3)
        if r.salir:
            self.salir()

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
            self.sonidos.tocar("error")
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
        self.agenda.cargar()  # por si se cambió desde la configuración o un archivo .ics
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
        self.sonidos.tocar("importante")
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

    def _preguntar(self, frase, al_confirmar, instrucciones=True):
        self.pendiente = (al_confirmar, time.time())
        if self.detector is not None:
            self.detector.esperando_confirmacion = True
        self._preguntas_hechas += 1
        if instrucciones and self._preguntas_hechas <= VECES_CON_INSTRUCCIONES:
            tecla = self.nombre_tecla()
            frase += f" {tecla} más Enter para sí; {tecla} más Escape para cancelar."
        self.sonidos.tocar("pregunta")
        self.decir(frase)

    def _quitar_pendiente(self):
        self.pendiente = None
        if self.detector is not None:
            self.detector.esperando_confirmacion = False

    def confirmar(self):
        if self.pendiente is None:
            return
        accion, hora = self.pendiente
        self._quitar_pendiente()
        if time.time() - hora > PREGUNTA_VENCE_SEGUNDOS:
            self.sonidos.tocar("error")
            self.decir("La pregunta ya venció. Vuelve a decir la orden.")
            return
        self.voz.callar()
        accion()

    def cancelar(self):
        if self.pendiente is None:
            return
        self._quitar_pendiente()
        self.voz.callar()
        modo = self.config.get("ordenes", "confirmacion")
        if modo in ("sonido", "mixta", "ambos"):
            self.sonidos.tocar("cancelar")
        if modo in ("frase", "ambos"):
            self.decir("Cancelado.")

    def salir(self):
        self.terminado.set()
        self.al_salir()
