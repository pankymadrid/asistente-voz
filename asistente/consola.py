# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Consola para escribir órdenes (Control derecho + F12). Rehecha en 0.2.8:

- Enter (o Control derecho + Enter) envía la orden y la consola se cierra sola,
  salvo que esté marcada la casilla "Mantener abierta" (se recuerda).
- Escape y Control + Escape cierran la consola.
- Historial como en PowerShell: flecha arriba trae la orden anterior (y la lee),
  flecha abajo las más nuevas. Traerla no la ejecuta. Se guarda entre sesiones,
  solo en la carpeta de datos del usuario (historial_consola.txt).
- Tab completa con la orden ya usada más probable y la lee; Tab otra vez, la
  siguiente; Shift + Tab, la anterior. Con la casilla vacía, Tab se mueve como
  siempre.
- Eco de palabras: al terminar una palabra (espacio o puntuación) la lee, salvo
  que NVDA ya diga las palabras escritas (se cambia en la configuración).
- Autocorrector (ver autocorrector.py): corrige la palabra al terminarla y lo
  dice; Retroceso justo después lo deshace; Control derecho + flecha abajo dice
  otras sugerencias y Enter elige la que se escuchó.
"""

import ctypes
import logging
import sys

import wx

from . import atajos, colores, descripciones, lectores, textos
from .configuracion import carpeta_datos
from .entender import normalizar
from .textos import t

log = logging.getLogger(__name__)

ARCHIVO_HISTORIAL = "historial_consola.txt"
MAXIMO_HISTORIAL = 200
SEPARADORES = set(" ,.;:!?¡¿)(\"'")


# ------------------------------------------------------------------ historial

class HistorialConsola:
    """Órdenes escritas, de la más vieja a la más nueva, como en PowerShell."""

    def __init__(self, carpeta=None):
        self.archivo = (carpeta or carpeta_datos()) / ARCHIVO_HISTORIAL
        self.ordenes = []
        self.posicion = None  # None: escribiendo una orden nueva
        self.cargar()

    def cargar(self):
        try:
            texto = self.archivo.read_text(encoding="utf-8-sig")
            self.ordenes = [o for o in texto.splitlines() if o.strip()][-MAXIMO_HISTORIAL:]
        except OSError:
            self.ordenes = []

    def guardar(self):
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            self.archivo.write_text("\n".join(self.ordenes[-MAXIMO_HISTORIAL:]) + "\n", encoding="utf-8")
        except OSError:
            log.exception("No se pudo guardar el historial de la consola")

    def agregar(self, orden):
        orden = orden.strip()
        if not orden:
            return
        if orden in self.ordenes:
            self.ordenes.remove(orden)  # la repetida pasa a ser la más nueva
        self.ordenes.append(orden)
        self.posicion = None
        self.guardar()

    def anterior(self):
        """Flecha arriba: la orden anterior, o None si no hay más."""
        if not self.ordenes:
            return None
        if self.posicion is None:
            self.posicion = len(self.ordenes) - 1
        elif self.posicion > 0:
            self.posicion -= 1
        else:
            return None
        return self.ordenes[self.posicion]

    def siguiente(self):
        """Flecha abajo: la orden más nueva que la actual; "" al volver a la casilla vacía."""
        if self.posicion is None:
            return None
        if self.posicion < len(self.ordenes) - 1:
            self.posicion += 1
            return self.ordenes[self.posicion]
        self.posicion = None
        return ""

    def sugerencias(self, comienzo, extra=()):
        """Órdenes que empiezan como 'comienzo': primero las usadas (las más nuevas
        primero), después las frases conocidas de Kuruf."""
        n = normalizar(comienzo)
        if not n:
            return []
        vistas, resultado = set(), []
        for orden in list(reversed(self.ordenes)) + list(extra):
            clave = normalizar(orden)
            if clave.startswith(n) and clave != n and clave not in vistas:
                vistas.add(clave)
                resultado.append(orden)
        return resultado


# ------------------------------------------------------------------ teclas

def tecla_asistente_apretada(config):
    """True si la tecla del asistente (Control derecho por defecto) está apretada."""
    from .teclado import VK_TECLAS

    vk = VK_TECLAS.get(config.get("teclado", "tecla"), 0xA3)
    if sys.platform != "win32":
        # 0.2.11: en Linux, lo que vio el teclado de X11 (distingue Control derecho e izquierdo).
        from . import teclado_linux

        return teclado_linux.apretada(vk)
    return bool(ctypes.windll.user32.GetKeyState(vk) & 0x8000)


def nvda_dice_palabras(archivo=None):
    """True si NVDA tiene activado "Decir palabras escritas" (speakTypedWords)."""
    from pathlib import Path
    import os

    if archivo is None and sys.platform != "win32":
        return orca_dice_palabras()
    archivo = Path(archivo) if archivo else Path(os.environ.get("APPDATA", "")) / "nvda" / "nvda.ini"
    teclado = atajos._seccion_configobj(archivo, "keyboard")
    if not teclado:
        return False  # lo de fábrica en NVDA: no dice las palabras
    return teclado.get("speakTypedWords", "False").strip().lower() in ("true", "1", "yes")


def orca_dice_palabras(archivo=None):
    """0.2.11: en Linux, True si Orca dice cada palabra escrita (enableEchoByWord)."""
    import json
    from pathlib import Path

    archivo = Path(archivo) if archivo else Path.home() / ".local" / "share" / "orca" / "user-settings.conf"
    try:
        datos = json.loads(Path(archivo).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    valores = [datos.get("general", {}).get("enableEchoByWord")]
    valores += [p.get("enableEchoByWord") for p in (datos.get("profiles") or {}).values() if isinstance(p, dict)]
    return any(v is True for v in valores)


def debe_decir_palabras(config, hay_lector=None, nvda_palabras=None):
    modo = config.get("consola", "eco_palabras")
    if modo == "nunca" or config.get("rendimiento", "liviano"):  # 0.2.10: el modo liviano lo apaga
        return False
    if modo == "siempre":
        return True
    hay_lector = lectores.lector_activo() if hay_lector is None else hay_lector
    nvda_palabras = nvda_dice_palabras() if nvda_palabras is None else nvda_palabras
    return not (hay_lector and nvda_palabras)


def ultima_palabra(texto, fin):
    """(inicio, palabra) de la palabra que termina justo antes de 'fin'."""
    inicio = fin
    while inicio > 0 and texto[inicio - 1] not in SEPARADORES:
        inicio -= 1
    return inicio, texto[inicio:fin]


# ------------------------------------------------------------------ ventana

class Consola(wx.Dialog):
    """Escribir una orden a Kuruf: lo mismo que se le diría por voz. No es modal."""

    def __init__(self, padre, nucleo):
        super().__init__(padre, title=t("consola.titulo"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.nucleo = nucleo
        self.config = nucleo.config
        self.historial = HistorialConsola()
        self._completar = None      # (comienzo, sugerencias, índice) mientras se usa Tab
        self._correccion = None     # (inicio, original, corregida, separador) para deshacer
        self._ignoradas = set()     # palabras que se dejaron como estaban
        self._eleccion = None       # (inicio, palabra, sugerencias, índice) de flecha abajo
        self._decir_palabras = debe_decir_palabras(self.config)
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        explicacion = wx.StaticText(panel, label=t("consola.explicacion_028"))
        s.Add(explicacion, 0, wx.ALL, 12)
        s.Add(wx.StaticText(panel, label=t("consola.orden")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.orden = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        s.Add(self.orden, 0, wx.EXPAND | wx.ALL, 12)
        self.mantener = wx.CheckBox(panel, label=t("consola.mantener"))
        self.mantener.SetValue(self.config.get("consola", "mantener_abierta"))
        s.Add(self.mantener, 0, wx.ALL, 12)
        s.Add(wx.StaticText(panel, label=t("consola.respuestas")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.respuestas = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        s.Add(self.respuestas, 1, wx.EXPAND | wx.ALL, 12)
        cerrar = wx.Button(panel, wx.ID_CANCEL, t("boton.cerrar"))
        self.boton_cerrar = cerrar
        s.Add(cerrar, 0, wx.ALL | wx.ALIGN_RIGHT, 12)
        descripciones.describir_clave(self.orden, "consola_orden")
        descripciones.describir_clave(self.mantener, "consola_mantener")
        descripciones.describir_clave(self.respuestas, "consola_respuestas")
        panel.SetSizer(s)
        self.orden.Bind(wx.EVT_TEXT_ENTER, self._enviar)
        self.orden.Bind(wx.EVT_CHAR, self._caracter)
        self.orden.Bind(wx.EVT_TEXT, self._texto_cambiado)
        self.mantener.Bind(wx.EVT_CHECKBOX, self._mantener_cambiado)
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        self.Bind(wx.EVT_BUTTON, lambda e: self.Close(), id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, self._cerrar)
        nucleo.oyentes_decir.append(self._oir)
        colores.aplicar(self, self.config.get("general", "colores"))
        descripciones.decir_al_enfocar(self, self._decir_sin_recordar,
                                       lambda: descripciones.hay_que_decirlas(self.config))
        self._tamano_grande()
        try:
            self.nucleo.autocorrector()  # prepara el diccionario en segundo plano
        except Exception:
            log.exception("No se pudo preparar el autocorrector")
        self._sonido("abrir_ventana")
        self.orden.SetFocus()

    def _tamano_grande(self):
        """Grande y centrada: dos tercios del ancho y la mitad del alto de la pantalla."""
        pantalla = wx.Display(max(0, wx.Display.GetFromWindow(self))).GetClientArea()
        ancho = max(self.GetSize().width, int(pantalla.width * 0.66))
        alto = max(self.GetSize().height, int(pantalla.height * 0.55))
        self.SetSize((min(ancho, int(pantalla.width * 0.96)), min(alto, int(pantalla.height * 0.94))))
        self.CentreOnScreen()

    # -------------------------------------------------------- hablar

    def _decir_sin_recordar(self, texto):
        try:
            self.nucleo.voz.decir(texto, recordar=False)
        except Exception:
            log.exception("No se pudo hablar")

    def _sonido(self, nombre):
        try:
            self.nucleo.sonidos.tocar(nombre)
        except Exception:
            log.exception("No se pudo tocar el sonido")

    # -------------------------------------------------------- teclas

    def _tecla(self, evento):
        codigo = evento.GetKeyCode()
        con_foco = wx.Window.FindFocus()
        en_orden = con_foco is self.orden
        if codigo == wx.WXK_ESCAPE:
            if self._eleccion is not None:
                self._eleccion = None
                self._decir_sin_recordar(t("consola.sugerencia_cancelada"))
                return
            self.Close()  # Escape o Control + Escape
            return
        if en_orden and codigo in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if self._eleccion is not None:
                self._elegir_sugerencia()
                return
            self._enviar(None)  # Enter o Control derecho + Enter
            return
        # 0.2.9: Enter en "Mantener abierta" o en las respuestas también envía lo escrito.
        if (codigo in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and con_foco is not self.boton_cerrar
                and self.orden.GetValue().strip()):
            self._enviar(None)
            self.orden.SetFocus()
            return
        if en_orden and codigo == self._vk_sugerencias() and tecla_asistente_apretada(self.config):
            self._otra_sugerencia()
            return
        if en_orden and codigo == wx.WXK_TAB and not evento.ControlDown() and not evento.AltDown():
            if self._tab(atras=evento.ShiftDown()):
                return
        if en_orden and codigo == wx.WXK_UP and not evento.HasAnyModifiers():
            self._historial(self.historial.anterior(), arriba=True)
            return
        if en_orden and codigo == wx.WXK_DOWN and not evento.HasAnyModifiers():
            self._historial(self.historial.siguiente(), arriba=False)
            return
        if en_orden and codigo == wx.WXK_BACK and self._correccion is not None:
            self._deshacer_correccion()
            return
        if codigo not in (wx.WXK_SHIFT, wx.WXK_CONTROL, wx.WXK_ALT, wx.WXK_TAB):
            self._eleccion = None
            self._completar = None
        evento.Skip()

    def _vk_sugerencias(self):
        tecla = atajos.tecla_de(self.config, "sugerencias")
        return {"flecha_abajo": wx.WXK_DOWN, "flecha_arriba": wx.WXK_UP}.get(
            tecla, atajos.TECLAS.get(tecla, (None, -1))[1])

    def _caracter(self, evento):
        """Al escribir un espacio o una puntuación, termina una palabra."""
        caracter = chr(evento.GetUnicodeKey()) if evento.GetUnicodeKey() else ""
        if caracter and caracter not in SEPARADORES:
            self._correccion = None
        evento.Skip()
        if caracter in SEPARADORES and caracter:
            wx.CallAfter(self._palabra_terminada, caracter)

    def _texto_cambiado(self, evento):
        evento.Skip()

    # -------------------------------------------------------- palabra terminada

    def _palabra_terminada(self, separador):
        if not self:
            return
        texto = self.orden.GetValue()
        fin = self.orden.GetInsertionPoint() - 1  # antes del separador recién escrito
        if fin <= 0 or fin > len(texto):
            return
        inicio, palabra = ultima_palabra(texto, fin)
        if not palabra:
            return
        corregida = None
        if self.config.get("consola", "autocorrector") and palabra not in self._ignoradas:
            try:
                corregida = self.nucleo.autocorrector().corregir(palabra)
            except Exception:
                log.exception("Error en el autocorrector")
        if corregida and corregida != palabra:
            nuevo = texto[:inicio] + corregida + texto[fin:]
            self.orden.ChangeValue(nuevo)
            self.orden.SetInsertionPoint(inicio + len(corregida) + 1)
            self._correccion = (inicio, palabra, corregida, separador)
            self._sonido("autocorreccion")
            self._decir_sin_recordar(t("consola.corregido", palabra=corregida))
            return
        self._correccion = None
        if self._decir_palabras:
            self._decir_sin_recordar(palabra)

    def _deshacer_correccion(self):
        """Retroceso justo después de corregir: vuelve la palabra original (como el celular)."""
        inicio, original, corregida, separador = self._correccion
        self._correccion = None
        texto = self.orden.GetValue()
        fin = inicio + len(corregida) + len(separador)
        if texto[inicio:fin] != corregida + separador:
            return
        self.orden.ChangeValue(texto[:inicio] + original + texto[fin:])
        self.orden.SetInsertionPoint(inicio + len(original))
        self._ignoradas.add(original)
        self._decir_sin_recordar(t("consola.deshecho", palabra=original))

    # -------------------------------------------------------- sugerencias (flecha abajo)

    def _palabra_actual(self):
        texto = self.orden.GetValue()
        fin = self.orden.GetInsertionPoint()
        while fin > 0 and texto[fin - 1] in " ":
            fin -= 1
        inicio, palabra = ultima_palabra(texto, fin)
        return inicio, palabra

    def _otra_sugerencia(self):
        if self._eleccion is None:
            inicio, palabra = self._palabra_actual()
            if not palabra:
                self._decir_sin_recordar(t("consola.sin_palabra"))
                return
            try:
                lista = self.nucleo.autocorrector().sugerencias(palabra)
            except Exception:
                log.exception("Error buscando sugerencias")
                lista = []
            if not lista:
                self._decir_sin_recordar(t("consola.sin_sugerencias", palabra=palabra))
                return
            self._eleccion = [inicio, palabra, lista, -1]
        eleccion = self._eleccion
        eleccion[3] = (eleccion[3] + 1) % len(eleccion[2])
        self._decir_sin_recordar(t("consola.sugerencia", n=eleccion[3] + 1, total=len(eleccion[2]),
                                   palabra=eleccion[2][eleccion[3]]))

    def _elegir_sugerencia(self):
        inicio, palabra, lista, i = self._eleccion
        self._eleccion = None
        texto = self.orden.GetValue()
        if texto[inicio:inicio + len(palabra)] != palabra:
            return
        nueva = lista[i]
        self.orden.ChangeValue(texto[:inicio] + nueva + texto[inicio + len(palabra):])
        self.orden.SetInsertionPoint(inicio + len(nueva))
        self._decir_sin_recordar(t("consola.elegida", palabra=nueva))

    # -------------------------------------------------------- historial y Tab

    def _poner(self, texto):
        self.orden.ChangeValue(texto)
        self.orden.SetInsertionPointEnd()
        self._correccion = None

    def _historial(self, orden, arriba):
        self._completar = None
        if orden is None:
            self._sonido("error")
            self._decir_sin_recordar(t("consola.historial_fin" if arriba else "consola.historial_nuevo"))
            return
        self._poner(orden)
        self._decir_sin_recordar(orden or t("consola.vacia"))

    def _tab(self, atras=False):
        """Tab completa con las órdenes usadas. Devuelve False si Tab debe moverse como siempre."""
        texto = self.orden.GetValue()
        if self._completar is None:
            if not texto.strip():
                return False
            frases = [f for o in self.nucleo.entendedor.ordenes if o.nivel < 4 for f in o.frases]
            lista = self.historial.sugerencias(texto, frases)
            if not lista:
                return False
            self._completar = [texto, lista, -1]
        comienzo, lista, i = self._completar
        i = (i - 1) % len(lista) if atras else (i + 1) % len(lista)
        self._completar[2] = i
        self._poner(lista[i])
        self._decir_sin_recordar(lista[i])
        return True

    # -------------------------------------------------------- enviar y cerrar

    def _enviar(self, evento):
        texto = self.orden.GetValue().strip()
        self._completar = None
        self._eleccion = None
        if not texto:
            log.info("Consola: Enter con la casilla vacía")
            return
        log.info("Consola: envío %r", texto)
        self.historial.agregar(texto)
        self.orden.ChangeValue("")
        self.respuestas.AppendText(t("consola.tu", texto=texto) + "\n")
        self.nucleo.enviar("escrito", texto)
        if not self.mantener.GetValue():
            wx.CallAfter(self.Close)

    def _mantener_cambiado(self, evento):
        self.config.set("consola", "mantener_abierta", self.mantener.GetValue())
        try:
            self.config.guardar()
        except OSError:
            log.exception("No se pudo guardar la casilla Mantener abierta")

    def _oir(self, texto):
        wx.CallAfter(self._agregar_respuesta, texto)

    def _agregar_respuesta(self, texto):
        if self:
            self.respuestas.AppendText(t("consola.asistente", texto=texto) + "\n")

    def _cerrar(self, evento):
        try:
            self.nucleo.oyentes_decir.remove(self._oir)
        except ValueError:
            pass
        self._sonido("cerrar_ventana")
        self.Destroy()
