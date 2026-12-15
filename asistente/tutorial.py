# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Tutorial de los comandos básicos (nuevo en 0.2.4).

Se abre al terminar la instalación y cada vez que arranca el asistente, salvo
que se marque la casilla "No volver a mostrar este tutorial al iniciar". También
se abre con Control derecho + T, diciendo "tutorial" o desde la configuración.

Los atajos que dice son los configurados de verdad (atajos.py), no un texto fijo:
si la persona cambió un atajo, el tutorial dice el nuevo.
"""

from . import atajos, textos
from .textos import t


def debe_mostrar_al_iniciar(config, pedido=False):
    """True si el tutorial se abre solo al arrancar: siempre que no se haya marcado
    "No volver a mostrar", o si lo pidió el instalador (--tutorial)."""
    return bool(pedido) or config.get("tutorial", "mostrar_al_iniciar")


def _atajo(config, atajo, tecla):
    """'Control derecho más F12', o una frase que dice que el atajo está desactivado."""
    return atajos.combinacion(config, atajo, tecla) or t("tutorial.desactivado")


def _paso_releer(config, tecla):
    """0.2.8: con NVDA se usan sus propias teclas; sin lector, el atajo de Kuruf."""
    import sys

    from . import lectores

    if lectores.lector_activo():
        if sys.platform != "win32":  # 0.2.11: las teclas de Orca, según su distribución
            portatil = "bloq_mayus" in atajos.teclas_nvda()
            return t("ayuda.releer_orca_portatil" if portatil else "ayuda.releer_orca_escritorio")
        return t("ayuda.releer_nvda")
    return t("ayuda.releer_sin_lector", atajo=_atajo(config, "leer_dictado", tecla))


def pasos(config):
    """Lista de textos: la introducción, un texto por paso y el cierre."""
    nombre = config.get("teclado", "tecla")
    tecla = textos.tecla(nombre)
    lista = [t("tutorial.intro", tecla_larga=t(f"tutorial.tecla_{nombre}", tecla))]
    numerados = [
        t("tutorial.paso_hablar", tecla=tecla),
        t("tutorial.paso_callar", tecla=tecla),
        t("tutorial.paso_preguntas", tecla=tecla),
        t("tutorial.paso_consola", atajo=_atajo(config, "consola", tecla)),
        t("tutorial.paso_titulo", atajo=_atajo(config, "titulo", tecla)),
        t("tutorial.paso_recomendaciones", atajo=_atajo(config, "recomendaciones", tecla)),
        t("tutorial.paso_tutorial", atajo=_atajo(config, "tutorial", tecla)),
        t("tutorial.paso_configuracion", atajo=_atajo(config, "configuracion", tecla)),
        t("tutorial.paso_dictar", atajo=_atajo(config, "dictar", tecla)),   # 0.2.6
        t("tutorial.paso_novedades"),                                        # 0.2.6
        t("tutorial.paso_ultimo", atajo=_atajo(config, "ultimo", tecla)),    # 0.2.8
        _paso_releer(config, tecla),                                         # 0.2.8
        t("tutorial.paso_consola_028", atajo=_atajo(config, "sugerencias", tecla)),  # 0.2.8
        t("tutorial.paso_sonidos"),                                          # 0.2.8
        t("tutorial.paso_dispositivos", microfono=_atajo(config, "microfono", tecla),  # 0.2.9
          salida=_atajo(config, "salida", tecla)),
        t("tutorial.paso_volumen"),                                          # 0.2.10
        t("tutorial.paso_lugares"),                                          # 0.2.10
        t("tutorial.paso_dialogos"),                                         # 0.2.10
        t("tutorial.paso_cerrar", tecla=tecla),
    ]
    lista += [f"{i}. {texto}" for i, texto in enumerate(numerados, 1)]
    lista.append(t("tutorial.final"))
    lista.append(t("tutorial.final_avanzada"))  # 0.2.6: recomendación de la configuración avanzada
    return lista


def texto_completo(config):
    return " ".join(pasos(config))
