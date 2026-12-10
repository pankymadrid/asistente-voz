# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.10: interfaz interna para que otro módulo se conecte al núcleo.

Pensado para un módulo futuro como "Kuruf Agent" (inteligencia artificial
local para órdenes complejas; ver arquitectura.md). No agrega peso: no importa
nada pesado ni abre hilos, y si nadie se conecta no hace nada.

Lo que ofrece:
  - ordenes(): la lista de órdenes que Kuruf ya sabe hacer (clave, frases,
    nivel, si llevan dato y cómo se piden).
  - entender(texto): qué orden de Kuruf es ese texto (o None).
  - pedir(texto): hace una orden como si la persona la hubiera dicho, con las
    MISMAS reglas de seguridad (preguntas, confirmación con la tecla, permisos).
    El módulo nunca puede saltarse una confirmación.
  - decir(texto): habla por Kuruf (NVDA o la voz del sistema).
  - ayudante: una función opcional que recibe lo que Kuruf no entendió y
    devuelve una lista de pedidos (órdenes en palabras de Kuruf, por ejemplo
    ["abre descargas", "qué botones hay"]) o un texto para decir, o None.

Licencia: Kuruf es GPL. Un módulo que use esta interfaz dentro del mismo
programa (importándolo) forma una obra derivada y también debe ser GPL. Ver
la nota de licencia en arquitectura.md.
"""

import logging

log = logging.getLogger(__name__)

MAXIMO_PEDIDOS = 5  # un ayudante no puede encadenar más órdenes que esto de una vez


class Conector:
    def __init__(self, nucleo):
        self.nucleo = nucleo
        self.ayudante = None

    # ------------------------------------------------------------ consultar

    def ordenes(self):
        """[{clave, frases, nivel, parametro, ayuda}] de las órdenes permitidas (nivel < 4)."""
        e = self.nucleo.entendedor
        e.recargar_si_cambio()
        return [{"clave": o.clave, "frases": list(o.frases), "nivel": o.nivel, "parametro": o.parametro,
                 "ayuda": o.ayuda} for o in e.ordenes if o.nivel < 4]

    def entender(self, texto):
        """{'clave', 'parametro'} de la orden que es el texto, o None."""
        intencion = self.nucleo.entendedor.entender(texto)
        if intencion is None:
            return None
        return {"clave": intencion.orden.clave, "parametro": intencion.parametro}

    # ------------------------------------------------------------ actuar

    def pedir(self, texto):
        """Hace la orden por la cola del núcleo (como si se hubiera escrito en la consola).
        Devuelve True si Kuruf la reconoce. Las preguntas y confirmaciones siguen igual."""
        if self.entender(texto) is None:
            return False
        self.nucleo.enviar("texto", texto)
        return True

    def decir(self, texto):
        self.nucleo.enviar("decir", texto)

    # ------------------------------------------------------------ cuando Kuruf no entiende

    def conectar_ayudante(self, funcion):
        """funcion(texto) -> lista de pedidos, texto para decir, o None."""
        self.ayudante = funcion

    def ayudar(self, texto):
        """Lo llama el núcleo cuando no entendió. True si el ayudante se hizo cargo."""
        if self.ayudante is None:
            return False
        try:
            respuesta = self.ayudante(texto)
        except Exception:
            log.exception("Error del ayudante conectado")
            return False
        if not respuesta:
            return False
        if isinstance(respuesta, str):
            self.decir(respuesta)
            return True
        hechos = 0
        for pedido in list(respuesta)[:MAXIMO_PEDIDOS]:
            if self.pedir(str(pedido)):
                hechos += 1
            else:
                log.warning("El ayudante pidió algo que Kuruf no conoce: %r", pedido)
        return hechos > 0
