# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Órdenes nuevas de la versión 0.2.10 (se mezcla con actuar.Acciones):

- Lugares del sistema: "abre el panel de control", "ir a descargas",
  "muéstrame la papelera", "qué lugares puedo abrir" (ver lugares.py y lugares.ini).
- Diálogos: "acepta", "sí", "no", "cancela", "cierra el diálogo",
  "haz clic en [nombre o número]" y "qué botones hay" (ver dialogos.py).
"""

import logging
import time

from . import dialogos, lugares, textos
from .textos import t

log = logging.getLogger(__name__)

LISTA_VENCE_SEGUNDOS = 180   # "haz clic en el 2" vale para la última lista de botones leída
LEER_BOTONES = 15            # cuántos botones se leen de una vez


class Acciones0210:
    """Usa self.nucleo, self.config, self._hacer, self._resultado (ver AccionesNuevas)."""

    leer_ventana = staticmethod(dialogos.leer_ventana)    # se reemplaza en las pruebas
    invocar_boton = staticmethod(dialogos.invocar)

    # ================================================================ lugares

    def lugar_pedido(self, nombre):
        """El lugar de lugares.ini con ese nombre, salvo que sea un nombre propio de la persona
        o de ordenes.ini (esos mandan: "abre configuración" sigue abriendo la de Kuruf)."""
        from .entender import normalizar

        n = normalizar(nombre)
        if n in self.nucleo.entendedor.todos_los_nombres() or n in self.nucleo.entendedor.carpetas:
            return None
        return lugares.buscar(nombre, textos.actual())

    def accion_lugar(self, intencion, confirmado):
        resto = lugares.separar_verbo(intencion.texto) or intencion.parametro
        lugar = lugares.buscar(resto, textos.actual()) if resto else None
        if lugar is None:
            return self._resultado(respuesta=self._lista_de_lugares())
        return self.abrir_lugar(lugar, intencion, confirmado)

    def accion_lugares_lista(self, intencion, confirmado):
        return self._resultado(respuesta=self._lista_de_lugares())

    def _lista_de_lugares(self):
        idioma = textos.actual()
        nombres = [lugar.nombre(idioma) for lugar in lugares.cargar()]
        return t("lugar.lista", lugares=", ".join(nombres))

    def abrir_lugar(self, lugar, intencion, confirmado):
        idioma = textos.actual()
        nombre = lugar.nombre(idioma)
        plan = lugares.planear(lugar, idioma)
        if plan.tipo == "carpeta":
            return self._abrir_carpeta_de_lugar(plan.dato, intencion, confirmado, plan.nota)
        if plan.tipo == "ninguno":
            return self._resultado(error=plan.nota or t("lugar.no_existe", nombre=nombre))
        if plan.tipo == "falta":
            return self._resultado(error=t("lugar.falta_programa", nombre=nombre, programa=plan.dato))
        try:
            self._hacer("lugar", lugar.clave, lambda: lugares.abrir(plan))
        except OSError:
            log.exception("No se pudo abrir el lugar %s", lugar.clave)
            return self._resultado(error=t("lugar.no_pude", nombre=nombre))
        self.nucleo.contexto["ultimo_abierto"] = nombre
        if plan.nota:
            return self._resultado(respuesta=plan.nota)
        return self._resultado(confirmacion=t("actuar.abriendo", nombre=nombre))

    def _abrir_carpeta_de_lugar(self, interno, intencion, confirmado, nota=""):
        """Las carpetas personales siguen el camino de "abre documentos" (con su permiso)."""
        from .entender import Intencion

        alias = next((a for _, (destino, a) in self.nucleo.entendedor.carpetas.items() if destino == interno),
                     None)
        if alias is None:
            return self._resultado(error=t("actuar.no_encontre", nombre=interno))
        r = self.accion_abrir(Intencion(intencion.orden, alias, intencion.texto), confirmado)
        if nota and r.confirmacion:
            r.respuesta, r.confirmacion = nota, None
        return r

    # ================================================================ diálogos

    def _ventana(self):
        """(Ventana, None) o (None, Resultado de error)."""
        try:
            ventana = self.leer_ventana()
        except dialogos.NoDisponible:
            return None, self._resultado(error=t("dialogo.no_disponible"))
        except OSError:
            log.exception("UI Automation no respondió")
            return None, self._resultado(error=t("dialogo.no_pude_leer"))
        if ventana is None:
            return None, self._resultado(error=t("dialogo.sin_ventana"))
        return ventana, None

    def _sinonimo(self, orden, intencion, confirmado):
        ventana, error = self._ventana()
        if error:
            return error
        try:
            elegidos = dialogos.elegir_por_sinonimo(ventana.botones, orden)
            if not elegidos:
                return self._resultado(error=t("dialogo.no_hay_boton", que=t(f"dialogo.que_{orden}"),
                                               botones=self._nombres_cortos(ventana)))
            return self._apretar(ventana, elegidos[0], confirmado)
        finally:
            ventana.soltar()

    def accion_dialogo_aceptar(self, intencion, confirmado):
        return self._sinonimo("aceptar", intencion, confirmado)

    def accion_dialogo_si(self, intencion, confirmado):
        return self._sinonimo("si", intencion, confirmado)

    def accion_dialogo_no(self, intencion, confirmado):
        return self._sinonimo("no", intencion, confirmado)

    def accion_dialogo_cancelar(self, intencion, confirmado):
        return self._sinonimo("cancelar", intencion, confirmado)

    def accion_dialogo_cerrar(self, intencion, confirmado):
        return self._sinonimo("cerrar", intencion, confirmado)

    def accion_dialogo_clic(self, intencion, confirmado):
        pedido = intencion.parametro
        ventana, error = self._ventana()
        if error:
            return error
        try:
            numero = dialogos.numero_pedido(pedido)
            lista = self._lista_reciente(ventana)
            if numero is not None and lista is not None:
                if not 1 <= numero <= len(lista):
                    return self._resultado(error=t("dialogo.numero_no", n=numero, total=len(lista)))
                nombre, orden_igual, _ = lista[numero - 1]
                iguales = [b for b in ventana.botones if b.nombre == nombre]
                if orden_igual >= len(iguales):
                    return self._resultado(error=t("dialogo.ya_no_esta", boton=nombre))
                return self._apretar(ventana, iguales[orden_igual], confirmado)
            elegidos = dialogos.elegir(ventana.botones, pedido)
            if not elegidos:
                return self._resultado(error=t("dialogo.no_encontre", boton=pedido,
                                               botones=self._nombres_cortos(ventana)))
            if len(elegidos) > 1:
                self._guardar_lista(ventana, elegidos)
                return self._resultado(respuesta=t("dialogo.varios", n=len(elegidos), boton=pedido,
                                                   lista=self._numerados(elegidos)))
            return self._apretar(ventana, elegidos[0], confirmado)
        finally:
            ventana.soltar()

    def accion_dialogo_botones(self, intencion, confirmado):
        ventana, error = self._ventana()
        if error:
            return error
        try:
            if not ventana.botones:
                return self._resultado(respuesta=t("dialogo.ninguno", titulo=ventana.titulo))
            visibles = [b for b in ventana.botones if b.visible] or ventana.botones
            self._guardar_lista(ventana, visibles)
            leer = visibles[:LEER_BOTONES]
            texto = t("dialogo.lista", titulo=ventana.titulo, n=len(visibles), lista=self._numerados(leer))
            if len(visibles) > LEER_BOTONES:
                texto += " " + t("dialogo.y_mas", n=len(visibles) - LEER_BOTONES)
            return self._resultado(respuesta=texto + " " + t("dialogo.como_apretar"))
        finally:
            ventana.soltar()

    # ------------------------------------------------------------ ayudas

    @staticmethod
    def _tipo(boton):
        return t("dialogo.tipo_enlace") if boton.tipo == "enlace" else t("dialogo.tipo_boton")

    def _numerados(self, botones):
        return "; ".join(f"{i}, {self._tipo(b)} {b.nombre}" for i, b in enumerate(botones, 1))

    def _nombres_cortos(self, ventana):
        nombres = [b.nombre for b in ventana.botones if b.visible][:8]
        return ", ".join(nombres) if nombres else t("dialogo.ninguno_corto")

    def _guardar_lista(self, ventana, botones):
        """Guarda la lista numerada para "haz clic en el 2": (nombre, cuál de los de igual
        nombre, tipo)."""
        lista = []
        for b in botones:
            iguales = [x for x in ventana.botones if x.nombre == b.nombre]
            lista.append((b.nombre, next(i for i, x in enumerate(iguales) if x is b), b.tipo))
        self.nucleo.contexto["botones"] = {"ventana": ventana.hwnd, "lista": lista, "hora": time.time()}

    def _lista_reciente(self, ventana):
        guardada = self.nucleo.contexto.get("botones")
        if (not guardada or guardada["ventana"] != ventana.hwnd
                or time.time() - guardada["hora"] > LISTA_VENCE_SEGUNDOS):
            return None
        return guardada["lista"]

    def _apretar(self, ventana, boton, confirmado):
        """Aprieta el botón; si parece delicado, antes pregunta y espera la tecla + Enter."""
        textos_ventana = (boton.nombre,) if ventana.navegador else (boton.nombre, ventana.titulo, ventana.texto)
        peligro = dialogos.es_peligroso(*textos_ventana)
        if peligro and not confirmado:
            iguales = [b for b in ventana.botones if b.nombre == boton.nombre]
            cual = next(i for i, b in enumerate(iguales) if b is boton)
            hwnd, nombre = ventana.hwnd, boton.nombre
            tecla = textos.tecla(self.config.get("teclado", "tecla"))
            log.info("Botón delicado %r (%s): pregunto antes", nombre, peligro)
            self.nucleo._preguntar(t("dialogo.peligro", boton=nombre, tecla=tecla),
                                   lambda: self._apretar_despues(hwnd, nombre, cual),
                                   instrucciones=False, solo_tecla=True)
            return self._resultado()
        return self._invocar(ventana, boton)

    def _apretar_despues(self, hwnd, nombre, cual):
        """Después de confirmar: vuelve a buscar el botón en la MISMA ventana."""
        ventana, error = self._ventana()
        if error:
            self.nucleo.ejecutar_resultado(error)
            return
        try:
            if ventana.hwnd != hwnd:
                self.nucleo.ejecutar_resultado(self._resultado(error=t("dialogo.ventana_cambio")))
                return
            iguales = [b for b in ventana.botones if b.nombre == nombre]
            if cual >= len(iguales):
                self.nucleo.ejecutar_resultado(self._resultado(error=t("dialogo.ya_no_esta", boton=nombre)))
                return
            self.nucleo.ejecutar_resultado(self._invocar(ventana, iguales[cual]))
        finally:
            ventana.soltar()

    def _invocar(self, ventana, boton):
        hecho = []
        try:
            self._hacer("clic", boton.nombre, lambda: hecho.append(self.invocar_boton(boton)))
        except OSError:
            log.exception("No se pudo apretar %r", boton.nombre)
            hecho = [False]
        if hecho and not hecho[0]:
            return self._resultado(error=t("dialogo.no_pude_apretar", boton=boton.nombre))
        log.info("Apreté %r en %r", boton.nombre, ventana.titulo)
        return self._resultado(confirmacion=t("dialogo.apretado", boton=boton.nombre), importante=True)
