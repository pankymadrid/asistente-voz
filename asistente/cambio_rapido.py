# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Nuevo en 0.2.9: cambio rápido de micrófono y de salida de sonido.

- Control derecho + M: el siguiente micrófono de la lista numerada (la misma de
  "qué micrófonos hay"); Control derecho + Shift + M: el anterior. Al llegar al
  último, vuelve al primero. Cambia el micrófono que usa Kuruf y lo deja
  guardado. Desde 0.2.10 cambia también el micrófono predeterminado de Windows
  (consola, multimedia y comunicaciones), para que lo usen todos los programas;
  los que tienen un micrófono fijo en su configuración (NVDA, Zoom, OBS) siguen
  con el suyo. En Linux, con pactl o wpctl.
- Control derecho + F9: la siguiente salida de sonido (parlantes, audífonos,
  televisor, Bluetooth); Control derecho + Shift + F9: la anterior. Cambia la
  salida predeterminada de Windows (Windows 10 no trae un atajo para esto).

Sin pedir confirmación: es rápido a propósito. Dice "Micrófono 2, micrófono
USB" con el sonido de cambio de dispositivo. Si el elegido no funciona (o el
micrófono no capta ningún sonido), se QUEDA en él y lo dice: nunca salta solo
al siguiente. Si no hay ninguno, lo dice y no hace nada más. Cualquier error se
anota y Kuruf sigue funcionando.
"""

import logging
import sys
import threading

from . import nombres_dispositivos as nd
from . import atajos, textos
from .textos import t

log = logging.getLogger(__name__)

SEGUNDOS_MEDIR = 0.8   # cuánto se escucha el micrófono nuevo para saber si capta algo
LARGO_NOMBRE_MME = 31  # Windows corta los nombres de los micrófonos en el sistema de audio de Kuruf


def siguiente_indice(actual, cuantos, paso):
    """Índice del siguiente (paso=1) o anterior (paso=-1), dando la vuelta.
    'actual' None: con paso 1 el primero, con paso -1 el último."""
    if cuantos <= 0:
        return None
    if actual is None:
        return 0 if paso > 0 else cuantos - 1
    return (actual + paso) % cuantos


def coinciden(nombre_kuruf, tecnico):
    """True si el nombre del micrófono de Kuruf (cortado a 31 letras por Windows)
    corresponde al nombre técnico completo de Windows."""
    if not nombre_kuruf or not tecnico:
        return False
    return (nombre_kuruf == tecnico or tecnico.startswith(nombre_kuruf)
            or nombre_kuruf.startswith(tecnico[:LARGO_NOMBRE_MME]))


def nombre_para_kuruf(tecnico, nombres_kuruf):
    """El nombre con que Kuruf abre ese micrófono, o None si no lo encuentra."""
    for nombre in nombres_kuruf:
        if nombre == tecnico:
            return nombre
    for nombre in nombres_kuruf:
        if coinciden(nombre, tecnico):
            return nombre
    return None


class CambioRapido:
    def __init__(self, nucleo):
        self.nucleo = nucleo
        self.config = nucleo.config

    # ------------------------------------------------------------ comunes

    def _tecla_asistente(self):
        return textos.tecla(self.config.get("teclado", "tecla"))

    def _combinacion(self, atajo):
        tecla = self._tecla_asistente()
        return atajos.combinacion(self.config, atajo, tecla) or tecla

    def _decir(self, texto):
        self.nucleo.decir(texto)

    def _simples(self, flujo_sistema, flujo_nd):
        from . import sistema

        lista = sistema.dispositivos(flujo_sistema)
        simples = nd.nombres_simples([n for _, n in lista], flujo_nd, textos.actual(), nd.Apodos())
        return lista, simples

    # ------------------------------------------------------------ micrófono

    def microfono(self, paso=1):
        from . import escuchar, sistema

        try:
            lista, simples = self._simples(sistema.ENTRADA, nd.ENTRADA)
        except Exception:
            log.exception("No se pudo leer la lista de micrófonos")
            self.nucleo.sonidos.tocar("error")
            self._decir(t("sistema.no_disponible"))
            return None
        if not simples:
            self.nucleo.sonidos.tocar("error")
            self._decir(t("rapido.sin_microfonos"))
            return None
        try:
            nombres_kuruf = escuchar.listar_microfonos()
        except Exception:
            log.exception("No se pudo leer los micrófonos de Kuruf")
            nombres_kuruf = []
        actual = self._indice_microfono_actual(simples, lista)
        i = siguiente_indice(actual, len(simples), paso)
        numero, simple, tecnico = simples[i]
        if sys.platform == "win32":
            nombre = nombre_para_kuruf(tecnico, nombres_kuruf)
        else:
            # 0.2.11: en Linux, Kuruf escucha el micrófono predeterminado (PipeWire o PulseAudio),
            # que se cambia aquí abajo con pactl o wpctl: así Kuruf y los demás usan el mismo.
            nombre = ""
        # Se queda en el elegido aunque falle: nunca salta solo al siguiente.
        self.config.set("microfono", "nombre", nombre if nombre is not None else tecnico[:LARGO_NOMBRE_MME])
        try:
            self.config.guardar()
        except OSError:
            log.exception("No se pudo guardar el micrófono elegido")
        # 0.2.10: también el micrófono predeterminado de Windows (consola, multimedia y
        # comunicaciones), para que lo usen todos los programas, igual que con la salida.
        general = self._cambiar_predeterminado(lista[i][0], sistema.ENTRADA)
        log.info("Cambio rápido de micrófono: %s (%r); predeterminado del sistema: %s",
                 numero, nombre or tecnico, "bien" if general else "falló")
        self.nucleo.sonidos.tocar("cambio_dispositivo")
        self._decir(t("rapido.microfono", n=numero, nombre=simple))
        if nombre is None:
            self._avisar_microfono(numero, "no_funciona")
        else:
            if not general:
                self._decir(t("rapido.microfono_general_no", n=numero,
                              atajo=self._combinacion("microfono")))
            threading.Thread(target=self._probar_microfono, args=(numero, nombre),
                             daemon=True, name="probar-microfono").start()
        return numero

    @staticmethod
    def _cambiar_predeterminado(ident, flujo):
        """Deja el dispositivo como predeterminado del sistema y revisa que quedó. True si quedó."""
        from . import sistema

        try:
            sistema.cambiar_predeterminado(ident)
            nuevo = sistema.predeterminado(flujo)
            return bool(nuevo and nuevo[0] == ident)
        except Exception:
            log.exception("No se pudo cambiar el dispositivo predeterminado a %r", ident)
            return False

    def _indice_microfono_actual(self, simples, lista):
        from . import sistema

        propio = self.config.get("microfono", "nombre")
        if propio:
            for i, (_, _, tecnico) in enumerate(simples):
                if coinciden(propio, tecnico):
                    return i
            return None
        try:  # Kuruf usa el predeterminado de Windows: se parte de ese
            defecto = sistema.predeterminado(sistema.ENTRADA)
        except Exception:
            defecto = None
        if defecto:
            for i, (ident, _) in enumerate(lista):
                if ident == defecto[0]:
                    return i
        return None

    def _probar_microfono(self, numero, nombre):
        """En otro hilo: lo abre y escucha un momento. Solo avisa si falla."""
        from . import microfono

        medidor = microfono.Medidor(nombre)
        try:
            if not medidor.abrir():
                self._avisar_microfono(numero, "no_funciona")
                return
            evento = threading.Event()
            evento.wait(SEGUNDOS_MEDIR)
            if medidor.maximo <= 0.0:  # silencio total: desconectado o silenciado
                self._avisar_microfono(numero, "no_capta")
        except Exception:
            log.exception("Error al probar el micrófono %r", nombre)
            self._avisar_microfono(numero, "no_funciona")
        finally:
            medidor.cerrar()

    def _avisar_microfono(self, numero, que):
        self.nucleo.enviar("decir", t(f"rapido.microfono_{que}", n=numero,
                                      atajo=self._combinacion("microfono")))

    # ------------------------------------------------------------ salida

    def salida(self, paso=1):
        from . import sistema

        try:
            lista, simples = self._simples(sistema.SALIDA, nd.SALIDA)
            defecto = sistema.predeterminado(sistema.SALIDA) if simples else None
        except Exception:
            log.exception("No se pudo leer la lista de salidas de sonido")
            self.nucleo.sonidos.tocar("error")
            self._decir(t("sistema.no_disponible"))
            return None
        if not simples:
            self.nucleo.sonidos.tocar("error")
            self._decir(t("rapido.sin_salidas"))
            return None
        actual = None
        if defecto:
            for i, (ident, _) in enumerate(lista):
                if ident == defecto[0]:
                    actual = i
        i = siguiente_indice(actual, len(simples), paso)
        numero, simple, _ = simples[i]
        ident = lista[i][0]
        funciona = self._cambiar_predeterminado(ident, sistema.SALIDA)
        log.info("Cambio rápido de salida: %s (%s)", numero, "bien" if funciona else "falló")
        self.nucleo.sonidos.tocar("cambio_dispositivo")
        self._decir(t("rapido.salida", n=numero, nombre=simple))
        if not funciona:
            self._decir(t("rapido.salida_no_funciona", n=numero, atajo=self._combinacion("salida")))
        return numero
