# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.8: "qué fue lo último que hiciste" (Control derecho + U).

Guarda las últimas 10 acciones con su resultado, solo en la memoria de este
computador (no se escribe en ningún archivo ni se envía). La primera vez dice
la última; cada U siguiente (antes de 10 segundos) dice la anterior.
"""

import collections
import threading
import time

MAXIMO = 10
SEGUIR_SEGUNDOS = 10  # U otra vez dentro de este tiempo: la acción anterior


class Historial:
    def __init__(self, maximo=MAXIMO):
        self._acciones = collections.deque(maxlen=maximo)
        self._candado = threading.Lock()
        self._posicion = None
        self._hora_consulta = 0.0

    def anotar(self, texto):
        if not texto:
            return
        with self._candado:
            self._acciones.append(texto)
            self._posicion = None

    def todas(self):
        with self._candado:
            return list(self._acciones)

    def __len__(self):
        return len(self._acciones)

    def siguiente(self, ahora=None):
        """La acción que toca decir: la última, o la anterior si se acaba de preguntar.
        Devuelve (número desde la última: 1, 2..., texto) o None si no hay nada."""
        ahora = time.time() if ahora is None else ahora
        with self._candado:
            if not self._acciones:
                return None
            seguir = self._posicion is not None and ahora - self._hora_consulta <= SEGUIR_SEGUNDOS
            self._posicion = self._posicion + 1 if seguir else 0
            if self._posicion >= len(self._acciones):
                self._posicion = len(self._acciones)  # se pasó del principio
                self._hora_consulta = ahora
                return (self._posicion + 1, None)
            self._hora_consulta = ahora
            return (self._posicion + 1, self._acciones[-1 - self._posicion])
