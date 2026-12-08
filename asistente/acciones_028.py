# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Órdenes nuevas de la versión 0.2.8 (se mezcla con actuar.Acciones):

- "qué fue lo último que hiciste" (también Control derecho + U).
- "enséñame los sonidos": los toca uno a uno con su explicación.
- "busca actualizaciones".
- "agrega la palabra ..." (autocorrector de la consola).
- Micrófonos y salidas con nombres simples y numerados, cambio por número,
  "nombre completo del 2" y apodos propios ("llama mi micrófono al micrófono 2").
"""

import logging
import threading
import time

from . import nombres_dispositivos as nd
from . import textos
from .textos import t

log = logging.getLogger(__name__)


class Acciones028:
    """Usa self.nucleo, self.config, self._resultado, self._sistema (ver AccionesNuevas)."""

    # ================================================================ lo último

    def accion_ultimo(self, intencion, confirmado):
        self.nucleo.decir_ultimo()
        return self._resultado()

    # ================================================================ sonidos

    def accion_ensename_sonidos(self, intencion, confirmado):
        from .sonidos import IDENTIFICABLES

        nucleo = self.nucleo
        if self.simular:
            return self._resultado(respuesta=t("sonidos.ensenar_inicio"))

        def ensenar():
            try:
                nucleo.voz.decir(t("sonidos.ensenar_inicio"), recordar=False)
                nucleo.voz.esperar(8)
                time.sleep(1.0)
                for clave in IDENTIFICABLES:
                    if nucleo.terminado.is_set():
                        return
                    nucleo.sonidos.tocar(clave, banco="identificables")
                    time.sleep(0.9)
                    nucleo.voz.decir(t(f"sonidoid.{clave}"), recordar=False)
                    nucleo.voz.esperar(8)
                    time.sleep(1.6)
                nucleo.voz.decir(t("sonidos.ensenar_fin"), recordar=False)
            except Exception:
                log.exception("No se pudieron enseñar los sonidos")

        threading.Thread(target=ensenar, daemon=True, name="ensenar-sonidos").start()
        return self._resultado()

    # ================================================================ actualizaciones

    def accion_buscar_actualizaciones(self, intencion, confirmado):
        from . import actualizaciones

        if self.simular:
            return self._resultado(respuesta=t("actualizar.prueba"))
        actualizaciones.buscar_y_ofrecer(self.nucleo, manual=True)
        return self._resultado(respuesta=t("actualizar.buscando"))

    # ================================================================ autocorrector

    def accion_agregar_palabra(self, intencion, confirmado):
        palabra = intencion.parametro.strip().strip("\"'“”«».,")
        if not palabra:
            return self._resultado(error=t("autocorrector.que_palabra"))
        self._hacer("agregar_palabra", palabra, lambda: self.nucleo.autocorrector().agregar(palabra))
        return self._resultado(confirmacion=t("autocorrector.agregada", palabra=palabra), importante=True)

    # ================================================================ dispositivos

    def _simples(self, flujo_sistema):
        """(lista simple [(n, nombre, técnico)], lista de sistema [(id, técnico)], error)."""
        from . import sistema

        lista, error = self._sistema(sistema.dispositivos, flujo_sistema)
        if error:
            return None, None, error
        flujo = nd.ENTRADA if flujo_sistema == sistema.ENTRADA else nd.SALIDA
        simples = nd.nombres_simples([n for _, n in lista], flujo, textos.actual(), nd.Apodos())
        return simples, lista, None

    def accion_microfonos_lista(self, intencion, confirmado):
        from . import sistema

        simples, _, error = self._simples(sistema.ENTRADA)
        if error:
            return error
        if not simples:
            return self._resultado(respuesta=t("mic.ninguno"))
        return self._resultado(respuesta=t("mic.lista", n=len(simples), lista=nd.frase_lista(simples)))

    def accion_salidas_lista(self, intencion, confirmado):
        from . import sistema

        simples, _, error = self._simples(sistema.SALIDA)
        if error:
            return error
        if not simples:
            return self._resultado(respuesta=t("sonido.ninguna"))
        return self._resultado(respuesta=t("sonido.lista", n=len(simples), lista=nd.frase_lista(simples)))

    def _dispositivo_pedido(self, flujo, nombre):
        """0.2.8: primero por número, apodo o nombre simple; si no, como antes."""
        from . import sistema

        simples, lista, error = self._simples(flujo)
        if error:
            return None, error
        fila = nd.buscar(nombre, simples) if nombre.strip() else None
        if fila is not None:
            for ident, tecnico in lista:
                if tecnico == fila[2]:
                    return (ident, fila[1]), None
        elegido = sistema.elegir(nombre, lista) if nombre.strip() and nd.numero_pedido(nombre) is None else None
        if elegido is None:
            clave = "sonido.no_encontre" if flujo == sistema.SALIDA else "mic.no_encontre"
            return None, self._resultado(error=t(clave, nombre=nombre, lista=nd.frase_lista(simples)))
        for n, simple, tecnico in simples:
            if tecnico == elegido[1]:
                return (elegido[0], simple), None
        return elegido, None

    def accion_nombre_completo(self, intencion, confirmado):
        from . import sistema

        texto = intencion.parametro
        es_salida = any(p in texto.lower() for p in ("salida", "output"))
        simples, _, error = self._simples(sistema.SALIDA if es_salida else sistema.ENTRADA)
        if error:
            return error
        fila = nd.buscar(texto, simples)
        if fila is None:
            return self._resultado(error=t("dispositivo.no_existe", lista=nd.frase_lista(simples)))
        return self._resultado(respuesta=t("dispositivo.nombre_completo", n=fila[0], nombre=fila[1],
                                           tecnico=fila[2]))

    def accion_apodo_dispositivo(self, intencion, confirmado):
        from . import sistema

        partes = nd.separar_apodo(intencion.parametro)
        if partes is None:
            return self._resultado(error=t("dispositivo.como_apodo"))
        apodo, destino, flujo = partes
        simples, _, error = self._simples(sistema.SALIDA if flujo == nd.SALIDA else sistema.ENTRADA)
        if error:
            return error
        fila = nd.buscar(destino, simples)
        if fila is None:
            return self._resultado(error=t("dispositivo.no_existe", lista=nd.frase_lista(simples)))
        self._hacer("apodo", f"{apodo} = {fila[2]}", lambda: nd.Apodos().poner(flujo, fila[2], apodo))
        return self._resultado(confirmacion=t("dispositivo.apodo_listo", apodo=apodo, n=fila[0]),
                               importante=True)
