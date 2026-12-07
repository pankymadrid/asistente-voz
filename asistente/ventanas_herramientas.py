# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Ventanas nuevas de la versión 0.2.3 (version-0.2.3.md):

- Consola: escribir una orden (Control derecho + F12).
- ¿Seguro que quieres cerrar el asistente? (Control derecho + Escape).
- Ayuda y contacto: enviar un error o un comentario, contacto, donaciones y desinstalar.
- Atajos de teclado.
- Conexión con inteligencias artificiales (preparada, sin conectar todavía).
- Calendario y agenda: avisos, ver y borrar eventos, importar y exportar .ics,
  y el calendario conectado (preparado, sin conectar todavía).
- Diccionario: instalación liviana o completa.
- Nuevo en 0.2.4: Tutorial, la pregunta "¿Seguro?" que también responde a
  Control derecho + Enter o Escape, y desinstalar (también en la configuración).
  Las ventanas principales usan textos.t() para el español y el inglés.

Mismas reglas de accesibilidad que ventana_config.py: controles estándar, cada
uno con su etiqueta antes y una letra para Alt; Enter acepta y Escape cierra.
"""

import datetime
import logging
import platform
import shutil
import subprocess
import sys
import threading
import urllib.parse
import webbrowser

import wx

from . import NOMBRE, VERSION, atajos, calendarios, colores, credenciales, diccionario, proveedores_ia
from . import configuracion as cfg
from . import textos, tutorial
from .agenda import decir_evento
from .configuracion import carpeta_datos, enlace
from .textos import t

log = logging.getLogger(__name__)

ANCHO = 480
REPOSITORIO_POR_DEFECTO = "https://github.com/pankymadrid/asistente-voz"


def _texto(padre, sizer, texto):
    t = wx.StaticText(padre, label=texto)
    t.Wrap(ANCHO)
    sizer.Add(t, 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)
    return t


def _agregar(sizer, control):
    sizer.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
    return control


def _boton(padre, sizer, texto, al_apretar):
    b = _agregar(sizer, wx.Button(padre, label=texto))
    b.Bind(wx.EVT_BUTTON, al_apretar)
    return b


def _choice(padre, sizer, etiqueta, opciones, valor):
    _texto(padre, sizer, etiqueta)
    c = _agregar(sizer, wx.Choice(padre, choices=list(opciones.values())))
    c.valores = list(opciones.keys())
    c.SetSelection(c.valores.index(valor) if valor in c.valores else 0)
    return c


def _valor(control):
    return control.valores[control.GetSelection()]


def _botones_aceptar(padre, sizer, solo_cerrar=False):
    botones = wx.StdDialogButtonSizer()
    if solo_cerrar:
        cerrar = wx.Button(padre, wx.ID_CANCEL, t("boton.cerrar"))
        botones.AddButton(cerrar)
    else:
        aceptar = wx.Button(padre, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(padre, wx.ID_CANCEL, t("boton.cancelar")))
    botones.Realize()
    sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)


def _terminar(dialogo, panel, sizer, config):
    panel.SetSizer(sizer)
    sizer.Fit(dialogo)
    colores.aplicar(dialogo, config.get("general", "colores") if config else "sistema")


def _aviso(padre, texto, titulo=NOMBRE, icono=wx.ICON_INFORMATION):
    wx.MessageBox(texto, titulo, wx.OK | icono, padre)


def _pregunta(padre, texto, titulo=NOMBRE, si=None, no=None):
    d = wx.MessageDialog(padre, texto, titulo, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
    d.SetYesNoLabels(si or t("boton.si"), no or t("boton.no"))
    try:
        return d.ShowModal() == wx.ID_YES
    finally:
        d.Destroy()


def repositorio():
    return enlace("repositorio") or enlace("codigo_fuente") or REPOSITORIO_POR_DEFECTO


# ------------------------------------------------------------------ consola

class Consola(wx.Dialog):
    """Escribir una orden al asistente: lo mismo que se le diría por voz.

    Enter ejecuta y Escape cierra. Las respuestas quedan en una lista que se
    puede leer con las flechas. No es modal: el asistente sigue funcionando.
    """

    def __init__(self, padre, nucleo):
        super().__init__(padre, title=t("consola.titulo"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.nucleo = nucleo
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, t("consola.explicacion"))
        _texto(panel, s, t("consola.orden"))
        self.orden = _agregar(s, wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER, size=(ANCHO, -1)))
        _texto(panel, s, t("consola.respuestas"))
        self.respuestas = _agregar(s, wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2, size=(ANCHO, 160)))
        _botones_aceptar(panel, s, solo_cerrar=True)
        self.orden.Bind(wx.EVT_TEXT_ENTER, self._enviar)
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        self.Bind(wx.EVT_BUTTON, lambda e: self.Close(), id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, self._cerrar)
        nucleo.oyentes_decir.append(self._oir)
        _terminar(self, panel, s, nucleo.config)
        self.orden.SetFocus()

    def _tecla(self, evento):
        if evento.GetKeyCode() == wx.WXK_ESCAPE:
            self.Close()
            return
        evento.Skip()

    def _enviar(self, evento):
        texto = self.orden.GetValue().strip()
        if not texto:
            return
        self.orden.SetValue("")
        self.respuestas.AppendText(t("consola.tu", texto=texto) + "\n")
        self.nucleo.enviar("escrito", texto)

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
        self.Destroy()


# ------------------------------------------------------------------ cerrar

class PreguntaCerrar(wx.Dialog):
    """¿Seguro que quieres cerrar el asistente? Sí cierra; No o Escape vuelve.

    Es una ventana propia (no un mensaje de Windows) para poder ponerla adelante
    aunque el asistente esté en segundo plano.
    """

    def __init__(self, padre, config=None):
        super().__init__(padre, title=t("cerrar.titulo"))
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, t("cerrar.pregunta"))
        fila = wx.BoxSizer(wx.HORIZONTAL)
        si = wx.Button(panel, wx.ID_YES, t("cerrar.si"))
        no = wx.Button(panel, wx.ID_NO, t("boton.no"))
        fila.Add(si, 0, wx.RIGHT, 8)
        fila.Add(no)
        s.Add(fila, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        si.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_YES))
        no.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_NO))
        self.SetEscapeId(wx.ID_NO)
        no.SetDefault()
        _terminar(self, panel, s, config)
        si.SetFocus()


# ------------------------------------------------------------------ ayuda y contacto

def _pagina_issues(titulo, cuerpo):
    base = repositorio().rstrip("/")
    parametros = urllib.parse.urlencode({"title": titulo, "body": cuerpo})
    return f"{base}/issues/new?{parametros}"


def datos_del_equipo():
    return f"Versión de Kuruf: {VERSION}\nSistema: {platform.platform()}\n"


def mostrar_archivo(ruta):
    """Abre la carpeta con el archivo marcado (para adjuntarlo)."""
    if sys.platform == "win32":
        subprocess.Popen(["explorer.exe", f"/select,{ruta}"])
    else:
        subprocess.Popen(["xdg-open", str(ruta.parent)])


def desinstalador():
    """Ruta del desinstalador de Windows, o None si el asistente no está instalado."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    ruta = cfg.PROYECTO / "unins000.exe"
    return ruta if ruta.exists() else None


class AyudaContacto(wx.Dialog):
    def __init__(self, padre, config, donaciones=None, al_desinstalar=None, nucleo=None, al_tutorial=None):
        super().__init__(padre, title=t("ayuda.titulo"))
        self.config = config
        self.donaciones = donaciones
        self.al_desinstalar = al_desinstalar
        self.nucleo = nucleo
        self.al_tutorial = al_tutorial
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, t("ayuda.explicacion"))
        primero = _boton(panel, s, t("ayuda.tutorial"), self._tutorial)
        _boton(panel, s, t("ayuda.error"), self._error)
        _boton(panel, s, t("ayuda.comentario"), self._comentario)
        _boton(panel, s, t("ayuda.contacto"), self._contacto)
        _boton(panel, s, t("ayuda.donaciones"), self._donaciones)
        _boton(panel, s, t("ayuda.desinstalar"), self._desinstalar)
        _botones_aceptar(panel, s, solo_cerrar=True)
        self.SetEscapeId(wx.ID_CANCEL)
        _terminar(self, panel, s, config)
        primero.SetFocus()

    def _error(self, evento):
        registro = carpeta_datos() / "asistente.log"
        adjuntar = registro.exists() and _pregunta(
            self, "¿Quieres adjuntar el registro de Kuruf (asistente.log)? Tiene las órdenes que "
                  "dijiste, lo que respondió Kuruf y los errores. No tiene contraseñas. "
                  "Si eliges Sí, se abre la carpeta con el archivo marcado, para que lo adjuntes en la "
                  "página.", "Enviar un error", "&Sí, adjuntar", "&No adjuntar")
        cuerpo = ("Qué pasó:\n\nQué esperabas que pasara:\n\nPasos para que vuelva a pasar:\n\n"
                  + datos_del_equipo())
        if adjuntar:
            cuerpo += "\n(Arrastra aquí el archivo asistente.log)\n"
            mostrar_archivo(registro)
        webbrowser.open(_pagina_issues("Error: ", cuerpo))

    def _comentario(self, evento):
        webbrowser.open(_pagina_issues("Comentario: ", "Mi comentario o sugerencia:\n\n" + datos_del_equipo()))

    def _contacto(self, evento):
        if _pregunta(self, f"Kuruf es un proyecto de software libre. Por ahora, el contacto es por la "
                           f"página del proyecto en GitHub: {repositorio()}. ¿La abro en el navegador?",
                     "Contacto", "&Abrir la página", "&No"):
            webbrowser.open(repositorio())

    def _donaciones(self, evento):
        from .donaciones import Donaciones
        from .ventanas_extra import OpcionesDonacion

        with OpcionesDonacion(self, self.donaciones or Donaciones(self.config)) as d:
            d.ShowModal()

    def _tutorial(self, evento):
        if self.al_tutorial:
            self.al_tutorial()
            return
        with Tutorial(self, self.config, self.nucleo) as d:
            d.ShowModal()

    def _desinstalar(self, evento):
        def cerrar_y_seguir(mensaje):
            self.EndModal(wx.ID_CANCEL)
            if self.al_desinstalar:
                self.al_desinstalar(mensaje)

        desinstalar(self, self.config, self.nucleo, cerrar_y_seguir)


# ------------------------------------------------------------------ desinstalar (0.2.4)

class PreguntaSegura(wx.Dialog):
    """Pregunta con Sí y No que también se responde con Control derecho + Enter (sí)
    o Control derecho + Escape (no). Lee la pregunta en voz alta. El foco queda en No."""

    def __init__(self, padre, texto, titulo, si, no, config=None, nucleo=None, hablada=None):
        super().__init__(padre, title=titulo)
        self.nucleo = nucleo
        self.hablada = hablada or texto
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, texto)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.si = wx.Button(panel, wx.ID_YES, si)
        self.no = wx.Button(panel, wx.ID_NO, no)
        fila.Add(self.si, 0, wx.RIGHT, 8)
        fila.Add(self.no)
        s.Add(fila, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        self.si.Bind(wx.EVT_BUTTON, lambda e: self.responder(True))
        self.no.Bind(wx.EVT_BUTTON, lambda e: self.responder(False))
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        self.SetEscapeId(wx.ID_NO)
        self.no.SetDefault()
        _terminar(self, panel, s, config)
        self.no.SetFocus()

    def _tecla(self, evento):
        if evento.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and evento.ControlDown():
            self.responder(True)
            return
        if evento.GetKeyCode() == wx.WXK_ESCAPE:
            self.responder(False)
            return
        evento.Skip()

    def responder(self, si):
        if self.IsModal():
            self.EndModal(wx.ID_YES if si else wx.ID_NO)

    def ShowModal(self):
        n = self.nucleo
        if n is not None:
            n.ventana_pregunta = lambda si: wx.CallAfter(self.responder, si)
            if n.detector is not None:
                n.detector.esperando_confirmacion = True
            wx.CallLater(700, n.enviar, "decir", self.hablada)
        try:
            return super().ShowModal()
        finally:
            if n is not None:
                n.ventana_pregunta = None
                if n.detector is not None and n.pendiente is None:
                    n.detector.esperando_confirmacion = False


def preguntar_seguro(padre, texto, titulo, si, no, config=None, nucleo=None, hablada=None):
    d = PreguntaSegura(padre, texto, titulo, si, no, config, nucleo, hablada)
    try:
        return d.ShowModal() == wx.ID_YES
    finally:
        d.Destroy()


def _nombre_tecla(config):
    return textos.tecla(config.get("teclado", "tecla")) if config else textos.tecla("control_derecho")


def desinstalar(padre, config, nucleo=None, al_desinstalar=None):
    """Botón "Desinstalar el asistente" (en la configuración y en Ayuda y contacto).

    Pregunta primero. Instalado: abre el desinstalador (unins000.exe), que pregunta
    si borrar los datos personales, y cierra el asistente. Portable: explica que basta
    con borrar la carpeta y ofrece borrar solo los datos personales.
    Devuelve True si se siguió adelante."""
    tecla = _nombre_tecla(config)
    pregunta = t("desinstalar.pregunta")
    if not preguntar_seguro(padre, pregunta, t("desinstalar.titulo"), t("desinstalar.si"), t("boton.no"),
                            config, nucleo, pregunta + " " + t("desinstalar.teclas", tecla=tecla)):
        return False
    al_desinstalar = al_desinstalar or (lambda mensaje: None)
    if cfg.es_portable():
        return _desinstalar_portable(padre, config, nucleo, al_desinstalar)
    if sys.platform != "win32":
        _aviso(padre, t("desinstalar.linux"), t("desinstalar.titulo"))
        return False
    ruta = desinstalador()
    if ruta is None:
        _aviso(padre, t("desinstalar.sin_instalar"), t("desinstalar.titulo"))
        return False
    subprocess.Popen([str(ruta)])
    al_desinstalar(t("desinstalar.cierro"))
    return True


def _desinstalar_portable(padre, config, nucleo, al_desinstalar):
    datos = carpeta_datos()
    texto = t("desinstalar.portable", carpeta=str(datos))
    if not preguntar_seguro(padre, texto, t("desinstalar.titulo"), t("desinstalar.borrar_datos"),
                            t("boton.no"), config, nucleo):
        return False
    borrar_datos_personales(datos)
    al_desinstalar(t("desinstalar.datos_borrados"))
    return True


def borrar_datos_personales(datos):
    """Borra la carpeta de datos (solo la de la versión portable, junto al programa)."""
    import logging as _logging

    # El registro está abierto: se cierra antes de borrarlo.
    raiz = _logging.getLogger()
    for manejador in list(raiz.handlers):
        if isinstance(manejador, _logging.FileHandler):
            raiz.removeHandler(manejador)
            manejador.close()
    if datos.exists() and datos.name == "datos" and datos.parent == cfg.PROYECTO:
        shutil.rmtree(datos, ignore_errors=True)
        return not datos.exists()
    return False


# ------------------------------------------------------------------ idioma (0.2.4)

PREGUNTA_IDIOMA = ("Elige el idioma. Choose your language. Español: aprieta 1. English: press 2. "
                   "Enter: español.")


class ElegirIdioma(wx.Dialog):
    """Primer inicio de la versión portable: la pregunta va en los dos idiomas."""

    def __init__(self, padre, actual="es"):
        super().__init__(padre, title="Idioma / Language")
        self.idioma = actual if actual in cfg.IDIOMAS else "es"
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, PREGUNTA_IDIOMA)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.botones = {}
        for numero, (clave, nombre) in enumerate(cfg.IDIOMAS.items(), 1):
            b = wx.Button(panel, label=f"&{numero}. {nombre}")
            b.Bind(wx.EVT_BUTTON, lambda e, k=clave: self.elegir(k))
            fila.Add(b, 0, wx.RIGHT, 8)
            self.botones[clave] = b
        s.Add(fila, 0, wx.ALL, 8)
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        _terminar(self, panel, s, None)
        self.botones["es"].SetDefault()
        self.botones["es"].SetFocus()

    def _tecla(self, evento):
        tecla = evento.GetKeyCode()
        numeros = {ord("1"): "es", ord("2"): "en", wx.WXK_NUMPAD1: "es", wx.WXK_NUMPAD2: "en"}
        if tecla in numeros:
            self.elegir(numeros[tecla])
        elif tecla == wx.WXK_ESCAPE:
            self.elegir(self.idioma)
        else:
            evento.Skip()

    def elegir(self, idioma):
        self.idioma = idioma
        if self.IsModal():
            self.EndModal(wx.ID_OK)


# ------------------------------------------------------------------ tutorial (0.2.4)

class CuadroPaso(wx.TextCtrl):
    """Cuadro de solo lectura que sí recibe el foco con Tab (wx los salta si son de una
    línea). NVDA lee el paso completo al llegar."""

    def AcceptsFocusFromKeyboard(self):
        return True


class Tutorial(wx.Dialog):
    """Tutorial de los comandos básicos. Cada parte es un cuadro de solo lectura que
    recibe el foco con Tab (NVDA la lee entera); después vienen la casilla y los botones."""

    def __init__(self, padre, config, nucleo=None, guardar=True):
        super().__init__(padre, title=t("tutorial.titulo"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.config = config
        self.nucleo = nucleo
        self.guardar = guardar
        self._leer_luego = None
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        self.pasos = tutorial.pasos(config)
        self.cuadros = []
        for i, texto in enumerate(self.pasos, 1):
            _texto(panel, s, t("tutorial.parte", n=i, total=len(self.pasos)))
            cuadro = _agregar(s, CuadroPaso(panel, value=texto, style=wx.TE_READONLY, size=(ANCHO + 160, -1)))
            cuadro.SetToolTip(texto)
            self.cuadros.append(cuadro)
        self.no_mostrar = _agregar(s, wx.CheckBox(panel, label=t("tutorial.no_mostrar")))
        self.no_mostrar.SetValue(not config.get("tutorial", "mostrar_al_iniciar"))
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for etiqueta, funcion in ((t("tutorial.leer"), self._leer), (t("tutorial.practicar"), self._practicar)):
            b = wx.Button(panel, label=etiqueta)
            b.Bind(wx.EVT_BUTTON, funcion)
            fila.Add(b, 0, wx.RIGHT, 8)
        cerrar = wx.Button(panel, wx.ID_CANCEL, t("tutorial.cerrar"))
        fila.Add(cerrar)
        s.Add(fila, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        self.SetEscapeId(wx.ID_CANCEL)
        self.Bind(wx.EVT_BUTTON, self._cerrar, id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, self._cerrar)
        _terminar(self, panel, s, config)
        self.cuadros[0].SetFocus()

    def texto(self):
        return " ".join(self.pasos)

    def _decir(self, texto):
        if self.nucleo is not None:
            self.nucleo.enviar("decir", texto)

    def leer_en_voz_alta(self, retraso=900):
        """Lo lee el asistente, un poco después de que NVDA diga dónde está el foco."""
        self._leer_luego = wx.CallLater(retraso, self._decir, self.texto())

    def _leer(self, evento):
        if self.nucleo is not None:
            self.nucleo.voz.callar()
        self._decir(self.texto())

    def _practicar(self, evento):
        if self.nucleo is not None:
            self.nucleo.voz.callar()
            self.nucleo.enviar("practicar")

    def guardar_casilla(self):
        mostrar = not self.no_mostrar.GetValue()
        if self.guardar and mostrar != self.config.get("tutorial", "mostrar_al_iniciar"):
            self.config.set("tutorial", "mostrar_al_iniciar", mostrar)
            self.config.guardar()

    def _cerrar(self, evento):
        if self._leer_luego is not None:
            self._leer_luego.Stop()
        self.guardar_casilla()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Destroy()


# ------------------------------------------------------------------ atajos

class Atajos(wx.Dialog):
    def __init__(self, padre, config, nombre_tecla="Control derecho"):
        super().__init__(padre, title="Atajos de teclado")
        self.config = config
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        teclas = atajos.teclas_nvda()
        nombres = " y ".join(atajos.TECLAS[t][0] for t in sorted(teclas))
        _texto(panel, s, f"Cada atajo es {nombre_tecla} más una tecla. Con el Control izquierdo, esas teclas "
                         f"siguen funcionando como siempre en cada programa. Tecla de tu lector de pantalla: "
                         f"{nombres}. Por eso, la opción automática de la configuración es {nombre_tecla} "
                         f"más {atajos.TECLAS[atajos.tecla_configuracion_automatica(teclas)][0]}.")
        self.opciones = {}
        letras = iter("123456789")
        for atajo, (descripcion, _) in atajos.ATAJOS.items():
            self.opciones[atajo] = _choice(panel, s, f"&{next(letras)}. {atajos.descripcion(atajo)}:", atajos.OPCIONES,
                                           config.get("atajos", atajo))
        _boton(panel, s, "&Restablecer los atajos de fábrica", self._restablecer)
        _botones_aceptar(panel, s)
        self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)
        _terminar(self, panel, s, config)
        self.opciones["titulo"].SetFocus()

    def _restablecer(self, evento):
        for atajo, (_, defecto) in atajos.ATAJOS.items():
            c = self.opciones[atajo]
            c.SetSelection(c.valores.index(defecto))

    def valores(self):
        return {atajo: _valor(c) for atajo, c in self.opciones.items()}

    def _aceptar(self, evento):
        usados = {}
        for atajo, valor in self.valores().items():
            tecla = atajos.tecla_configuracion_automatica() if valor == "auto" else valor
            if tecla == "desactivado":
                continue
            if tecla in usados:
                _aviso(self, f"Dos atajos usan la misma tecla ({atajos.TECLAS[tecla][0]}): "
                             f"{atajos.ATAJOS[usados[tecla]][0]} y {atajos.ATAJOS[atajo][0]}. Cambia uno.",
                       "Atajos repetidos", wx.ICON_WARNING)
                return
            usados[tecla] = atajo
        evento.Skip()

    def guardar_en(self, config):
        for atajo, valor in self.valores().items():
            config.set("atajos", atajo, valor)


# ------------------------------------------------------------------ inteligencias artificiales

def migrar_clave_ia(config):
    """Versiones anteriores guardaban la clave de la IA sin cifrar en config.ini: se pasa al
    llavero del sistema y se borra del archivo."""
    clave = config.get("ia", "clave")
    if not clave:
        return False
    proveedor = proveedores_ia.proveedor(config.get("ia", "proveedor")).clave
    try:
        credenciales.guardar("ia", proveedor, clave)
    except Exception:
        log.exception("No se pudo pasar la clave de la IA al llavero")
        return False
    config.set("ia", "clave", "")
    config.guardar()
    return True


class ConexionIA(wx.Dialog):
    def __init__(self, padre, config):
        super().__init__(padre, title="Conexión con inteligencias artificiales")
        self.config = config
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, "Preparación: la conexión real llega en la versión 0.3. Por ahora se elige el "
                         "servicio y se guarda la clave, pero no se envía nada a ningún servicio.")
        actual = proveedores_ia.proveedor(config.get("ia", "proveedor")).clave
        self.proveedor = _choice(panel, s, "&Servicio:", {p.clave: p.nombre for p in proveedores_ia.PROVEEDORES},
                                 actual)
        _texto(panel, s, "&Descripción y costo:")
        self.descripcion = _agregar(s, wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
                                                   size=(ANCHO, 80)))
        _texto(panel, s, "Dirección de la AP&I (solo para servicios compatibles o modelos locales):")
        self.direccion = _agregar(s, wx.TextCtrl(panel, value=config.get("ia", "direccion")))
        _texto(panel, s, "&Modelo (opcional; si lo dejas vacío, se usará uno recomendado):")
        self.modelo = _agregar(s, wx.TextCtrl(panel, value=config.get("ia", "modelo")))
        self.etiqueta_clave = _texto(panel, s, "")
        self.clave = _agregar(s, wx.TextCtrl(panel, style=wx.TE_PASSWORD))
        self.borrar = _boton(panel, s, "&Borrar la clave guardada de este servicio", self._borrar)
        self.pagina = _boton(panel, s, "&Abrir la página para crear una clave", self._abrir_pagina)
        _texto(panel, s, "Las claves se guardan cifradas con el Administrador de credenciales de Windows "
                         "(o el llavero en Linux), nunca en texto plano.")
        _botones_aceptar(panel, s)
        self.proveedor.Bind(wx.EVT_CHOICE, self._cambio)
        self._cambio(None)
        _terminar(self, panel, s, config)
        self.proveedor.SetFocus()

    def _elegido(self):
        return proveedores_ia.POR_CLAVE[_valor(self.proveedor)]

    def _cambio(self, evento):
        p = self._elegido()
        self.descripcion.SetValue(f"{p.descripcion} {p.costo}".strip())
        if evento is not None or not self.direccion.GetValue():
            self.direccion.SetValue(p.direccion)
        guardada = p.necesita_clave and credenciales.hay("ia", p.clave)
        estado = " Ya hay una clave guardada; escribe otra solo si quieres cambiarla." if guardada else ""
        self.etiqueta_clave.SetLabel(f"C&lave de API:{estado}")
        self.etiqueta_clave.Wrap(ANCHO)
        self.clave.SetValue("")
        for control in (self.clave, self.etiqueta_clave):
            control.Enable(p.necesita_clave)
        self.borrar.Enable(guardada)
        self.pagina.Enable(bool(p.pagina_claves))
        self.Layout()

    def _borrar(self, evento):
        p = self._elegido()
        if _pregunta(self, f"¿Borrar la clave guardada de {p.nombre}?", "Borrar la clave"):
            credenciales.borrar("ia", p.clave)
            self._cambio(None)

    def _abrir_pagina(self, evento):
        p = self._elegido()
        if p.pagina_claves:
            webbrowser.open(p.pagina_claves)

    def guardar_en(self, config):
        p = self._elegido()
        config.set("ia", "proveedor", p.clave)
        config.set("ia", "direccion", self.direccion.GetValue().strip())
        config.set("ia", "modelo", self.modelo.GetValue().strip())
        clave = self.clave.GetValue().strip()
        if clave and p.necesita_clave and cfg.es_portable():
            # Versión portable: el llavero es del computador prestado; no se deja nada ahí.
            _aviso(self, "En la versión portable no se guardan claves, porque quedarían en este computador. "
                         "No se guardó.", "Clave", wx.ICON_WARNING)
        elif clave and p.necesita_clave:
            try:
                credenciales.guardar("ia", p.clave, clave)
            except Exception:
                log.exception("No se pudo guardar la clave")
                _aviso(self, "No pude guardar la clave cifrada en este equipo. No se guardó.",
                       "Clave", wx.ICON_WARNING)


# ------------------------------------------------------------------ calendario y agenda

class CalendarioYAgenda(wx.Dialog):
    def __init__(self, padre, config, agenda):
        super().__init__(padre, title="Calendario y agenda")
        self.config = config
        self.agenda = agenda
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        self.aviso = _choice(panel, s, "&Avisar los eventos de la agenda:", cfg.AVISO_AGENDA,
                             config.get("agenda", "aviso_minutos"))
        _texto(panel, s, "&Próximos eventos:")
        self.lista = _agregar(s, wx.ListBox(panel, size=(ANCHO, 140)))
        _boton(panel, s, "&Borrar el evento elegido...", self._borrar)
        _boton(panel, s, "&Importar un archivo .ics...", self._importar)
        _boton(panel, s, "&Exportar la agenda a un archivo .ics...", self._exportar)
        self.calendario = _choice(panel, s, "&Calendario conectado (preparado, sin conectar todavía):",
                                  cfg.CALENDARIOS, config.get("calendario", "proveedor"))
        _texto(panel, s, "C&uenta (por ejemplo, tu correo):")
        self.cuenta = _agregar(s, wx.TextCtrl(panel, value=config.get("calendario", "cuenta")))
        _texto(panel, s, "&Dirección CalDAV o .ics (solo para esos tipos):")
        self.direccion = _agregar(s, wx.TextCtrl(panel, value=config.get("calendario", "direccion")))
        _boton(panel, s, "C&onectar el calendario", self._conectar)
        _botones_aceptar(panel, s)
        self._llenar()
        _terminar(self, panel, s, config)
        self.aviso.SetFocus()

    def _llenar(self):
        self.agenda.cargar()
        ahora = datetime.datetime.now() - datetime.timedelta(hours=12)
        self._eventos = [e for e in sorted(self.agenda.eventos, key=lambda e: e["inicio"]) if e.inicio >= ahora]
        self.lista.Set([decir_evento(e) for e in self._eventos] or ["No hay eventos próximos."])
        self.lista.SetSelection(0)

    def _borrar(self, evento):
        i = self.lista.GetSelection()
        if i == wx.NOT_FOUND or i >= len(self._eventos):
            return
        e = self._eventos[i]
        if _pregunta(self, f"¿Borro de la agenda: {decir_evento(e)}?", "Borrar el evento"):
            self.agenda.borrar(e)
            self._llenar()
        self.lista.SetFocus()

    def _importar(self, evento):
        with wx.FileDialog(self, "Elige el archivo .ics", wildcard="Calendario (*.ics)|*.ics",
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            ruta = d.GetPath()
        try:
            n = self.agenda.importar_ics(ruta)
        except (OSError, ValueError):
            log.exception("No se pudo importar el .ics")
            _aviso(self, "No pude leer ese archivo.", "Importar", wx.ICON_WARNING)
            return
        _aviso(self, f"Agregué {n} eventos a la agenda." if n != 1 else "Agregué 1 evento a la agenda.",
               "Importar")
        self._llenar()

    def _exportar(self, evento):
        with wx.FileDialog(self, "Guardar la agenda como", defaultFile="agenda.ics",
                           wildcard="Calendario (*.ics)|*.ics",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            ruta = d.GetPath()
        try:
            n = self.agenda.exportar_ics(ruta)
        except OSError:
            _aviso(self, "No pude guardar el archivo.", "Exportar", wx.ICON_WARNING)
            return
        _aviso(self, f"Guardé {n} eventos en {ruta}.", "Exportar")

    def _conectar(self, evento):
        _, explicacion = calendarios.conectar(_valor(self.calendario))
        _aviso(self, explicacion, "Conectar el calendario")

    def guardar_en(self, config):
        config.set("agenda", "aviso_minutos", _valor(self.aviso))
        config.set("calendario", "proveedor", _valor(self.calendario))
        config.set("calendario", "cuenta", self.cuenta.GetValue().strip())
        config.set("calendario", "direccion", self.direccion.GetValue().strip())


# ------------------------------------------------------------------ diccionario

class Diccionario(wx.Dialog):
    def __init__(self, padre, config, al_decir=None):
        super().__init__(padre, title="Diccionario")
        self.config = config
        self.al_decir = al_decir or (lambda texto: None)
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, "Para preguntar: qué significa, y la palabra. Fuente: Wikcionario en español "
                         "(licencia CC BY-SA). Solo se envía a internet la palabra buscada.")
        self.instalacion = _choice(panel, s, "&Instalación del diccionario:", cfg.INSTALACION,
                                   config.get("diccionario", "instalacion"))
        local = diccionario.diccionario_local()
        estado = (f"Hay un diccionario sin internet en este equipo: {local}." if local else
                  "Todavía no hay un diccionario sin internet en este equipo.")
        _texto(panel, s, estado)
        _boton(panel, s, "&Preparar el diccionario sin internet...", self._preparar)
        _botones_aceptar(panel, s)
        _terminar(self, panel, s, config)
        self.instalacion.SetFocus()

    def _preparar(self, evento):
        from . import diccionario_local

        if not _pregunta(self, diccionario_local.TEXTO_PREGUNTA, "Diccionario sin internet",
                         "&Sí, descargar y preparar", "&No"):
            return
        threading.Thread(target=diccionario_local.preparar, args=(self.al_decir,), daemon=True,
                         name="diccionario").start()
        _aviso(self, "Empecé a preparar el diccionario. Te aviso con la voz cuando termine; "
                     "puedes seguir usando el computador.", "Diccionario")

    def guardar_en(self, config):
        config.set("diccionario", "instalacion", _valor(self.instalacion))

