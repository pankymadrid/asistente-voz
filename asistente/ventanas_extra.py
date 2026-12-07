# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Ventanas nuevas de la versión 0.2.1 (ver instalador-y-primer-inicio.md):
primer inicio y perfil, donaciones, registro voluntario y confirmar sin
contraseña. Mismas reglas de accesibilidad que ventana_config.py.
"""

import logging
import subprocess
import sys
import webbrowser

import wx

from . import colores
from . import configuracion as cfg
from . import donaciones as don
from . import permiso_sistema

log = logging.getLogger(__name__)

ANCHO_TEXTO = 460


def _texto(padre, sizer, texto):
    t = wx.StaticText(padre, label=texto)
    t.Wrap(ANCHO_TEXTO)
    sizer.Add(t, 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)
    return t


def _agregar(sizer, control):
    sizer.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
    return control


def _fila_botones(padre, sizer, botones):
    """botones: lista de (id, texto). El primero es el predeterminado (Enter)."""
    fila = wx.BoxSizer(wx.HORIZONTAL)
    creados = []
    for ident, texto in botones:
        b = wx.Button(padre, ident, texto)
        fila.Add(b, 0, wx.RIGHT, 8)
        creados.append(b)
    if creados:
        creados[0].SetDefault()
    sizer.Add(fila, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
    return creados


def _terminar(dialogo, panel, sizer, config):
    panel.SetSizer(sizer)
    sizer.Fit(dialogo)
    colores.aplicar(dialogo, config.get("general", "colores") if config else "sistema")


def abrir_enlace(padre, url, sin_enlace=don.TEXTO_SIN_PAGINA):
    """Abre la dirección en el navegador. Devuelve False si todavía no hay dirección."""
    if not url:
        wx.MessageBox(sin_enlace, "Todavía no está lista", wx.OK | wx.ICON_INFORMATION, padre)
        return False
    webbrowser.open(url)
    return True


def abrir_documento(ruta):
    if sys.platform == "win32":
        subprocess.Popen(["notepad.exe", str(ruta)])
    else:
        subprocess.Popen(["xdg-open", str(ruta)])


# ------------------------------------------------------------ primer inicio

class Perfil(wx.Dialog):
    """Personal o compartido, y nombre opcional. Sirve para el primer inicio y la configuración."""

    def __init__(self, padre, config, primera_vez=False, saludo=None, despedidas=None):
        titulo = "Bienvenida al asistente de voz" if primera_vez else "Tu perfil"
        super().__init__(padre, title=titulo)
        self.config = config
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        if primera_vez:
            _texto(panel, s, "Hola. Antes de empezar, dos preguntas cortas. "
                             "Puedes cambiar las respuestas después en la configuración.")
        _texto(panel, s, "¿Este computador es personal o compartido?")
        self.personal = _agregar(s, wx.RadioButton(
            panel, label="&Personal: lo uso solo yo", style=wx.RB_GROUP))
        self.compartido = _agregar(s, wx.RadioButton(
            panel, label="&Compartido: lo usan varias personas (no guarda datos personales)"))
        tipo = config.get("perfil", "tipo_equipo")
        (self.compartido if tipo == "compartido" else self.personal).SetValue(True)
        self.etiqueta_nombre = _texto(panel, s, "¿Cómo quieres que te trate? &Nombre o sobrenombre (opcional):")
        self.nombre = _agregar(s, wx.TextCtrl(panel, value=config.get("perfil", "nombre")))
        _texto(panel, s, "Se guarda solo en este computador, en tu carpeta de usuario. "
                         "Nunca se envía a internet.")
        # Nuevo en 0.2.3: saludo al iniciar y frase de despedida al cerrar o apagar.
        self.saludo = _agregar(s, wx.CheckBox(panel, label="&Saludarme al iniciar"))
        self.saludo.SetValue(config.get("general", "saludo") if saludo is None else saludo)
        self.despedidas = _agregar(s, wx.CheckBox(
            panel, label="&Despedirse con una frase al azar al cerrar el asistente o apagar el equipo"))
        self.despedidas.SetValue(config.get("general", "despedidas") if despedidas is None else despedidas)
        if not primera_vez:
            borrar = _agregar(s, wx.Button(panel, label="&Borrar mi nombre"))
            borrar.Bind(wx.EVT_BUTTON, lambda e: (self.nombre.SetValue(""), self.nombre.SetFocus()))
        textos = [(wx.ID_OK, "Aceptar")]
        textos.append((wx.ID_CANCEL, "Decidir después" if primera_vez else "Cancelar"))
        _fila_botones(panel, s, textos)
        for radio in (self.personal, self.compartido):
            radio.Bind(wx.EVT_RADIOBUTTON, self._cambio)
        self._cambio(None)
        _terminar(self, panel, s, config)
        (self.compartido if tipo == "compartido" else self.personal).SetFocus()

    def _cambio(self, evento):
        personal = self.personal.GetValue()
        self.nombre.Enable(personal)
        self.etiqueta_nombre.Enable(personal)

    def guardar_en(self, config):
        config.set("general", "saludo", self.saludo.GetValue())
        config.set("general", "despedidas", self.despedidas.GetValue())
        if self.personal.GetValue():
            config.set("perfil", "tipo_equipo", "personal")
            config.set("perfil", "nombre", self.nombre.GetValue().strip())
        else:
            # Compartido: no guarda datos personales y trata a todos de forma neutra.
            config.set("perfil", "tipo_equipo", "compartido")
            config.set("perfil", "nombre", "")


# -------------------------------------------------------------- donaciones

class VentanaDonacion(wx.Dialog):
    """La ventana mensual ("pedir") o el agradecimiento anual ("agradecer")."""

    ID_DONAR = wx.NewIdRef()
    ID_YA_DONE = wx.NewIdRef()

    def __init__(self, padre, donaciones, que="pedir"):
        titulo = "Gracias por tu apoyo" if que == "agradecer" else "Apoya al asistente de voz"
        super().__init__(padre, title=titulo)
        self.donaciones = donaciones
        self.que = que
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, don.TEXTO_AGRADECER if que == "agradecer" else don.TEXTO_PEDIR)
        if que == "agradecer":
            botones = [(self.ID_DONAR, "&Donar de nuevo"), (wx.ID_CANCEL, "&Ahora no")]
        else:
            botones = [(self.ID_DONAR, "&Donar"), (self.ID_YA_DONE, "&Ya doné"),
                       (wx.ID_CANCEL, "&Recordarme el próximo mes")]
        creados = _fila_botones(panel, s, botones)
        if que != "agradecer":
            codigo = _agregar(s, wx.Button(panel, label="Tengo un &código de agradecimiento..."))
            codigo.Bind(wx.EVT_BUTTON, self._codigo)
        self.Bind(wx.EVT_BUTTON, self._donar, id=self.ID_DONAR)
        self.Bind(wx.EVT_BUTTON, self._ya_done, id=self.ID_YA_DONE)
        _terminar(self, panel, s, donaciones.config)
        creados[0].SetFocus()

    def _donar(self, evento):
        if abrir_enlace(self, don.pagina_donaciones()) and self.que == "pedir":
            self.donaciones.ya_done()  # donó desde la ventana: no se vuelve a pedir
        self.EndModal(wx.ID_OK)

    def _ya_done(self, evento):
        self.donaciones.ya_done()
        wx.MessageBox("Muchas gracias por tu donativo. Ya no volveré a pedírtelo.",
                      "Gracias", wx.OK | wx.ICON_INFORMATION, self)
        self.EndModal(wx.ID_OK)

    def _codigo(self, evento):
        if pedir_codigo(self, self.donaciones):
            self.EndModal(wx.ID_OK)


def pedir_codigo(padre, donaciones):
    """Pide un código de agradecimiento y lo revisa sin internet."""
    with wx.TextEntryDialog(padre, "Escribe o pega tu código de agradecimiento. "
                                   "Puede tener guiones y espacios.",
                            "Código de agradecimiento") as d:
        if d.ShowModal() != wx.ID_OK or not d.GetValue().strip():
            return None
        texto = d.GetValue()
    info = donaciones.usar_codigo(texto)
    if info is None:
        wx.MessageBox("Ese código no es válido. Revisa que esté completo.",
                      "Código no válido", wx.OK | wx.ICON_WARNING, padre)
        return None
    wx.MessageBox(f"Código válido ({don.TIPOS[info['tipo']]}). ¡Muchas gracias por tu apoyo! "
                  "Ya no volveré a pedirte donaciones.", "Gracias", wx.OK | wx.ICON_INFORMATION, padre)
    return info


class OpcionesDonacion(wx.Dialog):
    """Desde la configuración: donar en cualquier momento, código y registro."""

    def __init__(self, padre, donaciones):
        super().__init__(padre, title="Donaciones y registro voluntario")
        self.donaciones = donaciones
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        estado = ("Gracias: ya apoyaste el proyecto. No te volveré a pedir donaciones cada mes."
                  if donaciones.ya_dono else
                  "El asistente es gratuito y libre. Donar es voluntario y nunca bloquea nada.")
        self.estado = _texto(panel, s, estado)
        b = _agregar(s, wx.Button(panel, label="&Donar ahora"))
        b.Bind(wx.EVT_BUTTON, lambda e: abrir_enlace(self, don.pagina_donaciones()))
        b.SetFocus()
        b = _agregar(s, wx.Button(panel, label="Ingresar un &código de agradecimiento..."))
        b.Bind(wx.EVT_BUTTON, self._codigo)
        b = _agregar(s, wx.Button(panel, label="&Registro voluntario de donantes..."))
        b.Bind(wx.EVT_BUTTON, self._registro)
        b = _agregar(s, wx.Button(panel, label="Leer la política de &privacidad"))
        b.Bind(wx.EVT_BUTTON, lambda e: abrir_documento(cfg.PROYECTO / "PRIVACIDAD.md"))
        _fila_botones(panel, s, [(wx.ID_CANCEL, "Cerrar")])
        self.SetEscapeId(wx.ID_CANCEL)
        _terminar(self, panel, s, donaciones.config)

    def _codigo(self, evento):
        if pedir_codigo(self, self.donaciones):
            self.estado.SetLabel("Gracias: ya apoyaste el proyecto.")

    def _registro(self, evento):
        config = self.donaciones.config
        with Registro(self, config) as d:
            r = d.ShowModal()
            if r == wx.ID_OK:
                d.guardar_en(config)
            elif r == Registro.ID_BORRAR:
                config.borrar_seccion("registro")
            else:
                return
        try:
            config.guardar()
        except OSError:
            log.exception("No se pudo guardar el registro")


class Registro(wx.Dialog):
    """Registro voluntario de donantes. Se guarda solo en este computador."""

    ID_BORRAR = wx.NewIdRef()

    def __init__(self, padre, config):
        super().__init__(padre, title="Registro voluntario de donantes")
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _texto(panel, s, "Registrarse es voluntario. Sirve para recordar que apoyaste el proyecto. "
                         "Los datos se guardan solo en este computador y nada se envía a internet "
                         "sin tu permiso. Puedes cambiarlos o borrarlos aquí cuando quieras.")
        _texto(panel, s, "&Nombre o sobrenombre (opcional):")
        self.nombre = _agregar(s, wx.TextCtrl(panel, value=config.get("registro", "nombre")))
        _texto(panel, s, "C&orreo (opcional):")
        self.correo = _agregar(s, wx.TextCtrl(panel, value=config.get("registro", "correo")))
        _texto(panel, s, "&Tipo de uso:")
        usos = {k: v for k, v in cfg.USO.items() if k}
        self.uso = _agregar(s, wx.Choice(panel, choices=list(usos.values())))
        self.uso.valores = list(usos.keys())
        actual = config.get("registro", "uso") or "personal"
        self.uso.SetSelection(self.uso.valores.index(actual))
        self.plan = _texto(panel, s, don.TEXTO_PLAN_EMPRESARIAL)
        self.mas = _agregar(s, wx.Button(panel, label="&Más información del plan empresarial"))
        self.mas.Bind(wx.EVT_BUTTON, lambda e: abrir_enlace(
            self, don.pagina_plan_empresarial(), "La página del plan empresarial todavía no está lista."))
        self.uso.Bind(wx.EVT_CHOICE, self._cambio)
        b = _agregar(s, wx.Button(panel, label="Leer la política de &privacidad"))
        b.Bind(wx.EVT_BUTTON, lambda e: abrir_documento(cfg.PROYECTO / "PRIVACIDAD.md"))
        _fila_botones(panel, s, [(wx.ID_OK, "&Guardar"), (self.ID_BORRAR, "&Borrar mis datos"),
                                 (wx.ID_CANCEL, "Cancelar")])
        self.Bind(wx.EVT_BUTTON, self._borrar, id=self.ID_BORRAR)
        self.panel, self.sizer = panel, s
        self._cambio(None)
        _terminar(self, panel, s, config)
        self.nombre.SetFocus()

    def _cambio(self, evento):
        empresa = self.uso.valores[self.uso.GetSelection()] == "empresa"
        self.sizer.Show(self.plan, empresa)
        self.sizer.Show(self.mas, empresa)
        self.sizer.Layout()
        self.Fit()

    def _borrar(self, evento):
        if wx.MessageBox("¿Borrar tu nombre, correo y tipo de uso del registro?", "Borrar mis datos",
                         wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) == wx.YES:
            self.EndModal(self.ID_BORRAR)

    def guardar_en(self, config):
        config.set("registro", "nombre", self.nombre.GetValue().strip())
        config.set("registro", "correo", self.correo.GetValue().strip())
        config.set("registro", "uso", self.uso.valores[self.uso.GetSelection()])


# -------------------------------------------------- confirmar sin contraseña

class ConfirmarSinContrasena(wx.Dialog):
    """La cuenta no tiene contraseña: se confirma con Control derecho + Enter."""

    def __init__(self, padre, motivo, nombre_tecla="Control derecho", vk=0xA3):
        super().__init__(padre, title="Confirma que eres tú")
        self.vk = vk
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        self.texto = wx.TextCtrl(panel, value=(
            f"{motivo} Tu cuenta de Windows no tiene contraseña. Para confirmar, aprieta "
            f"{nombre_tecla} más Enter. Para cancelar, aprieta Escape."),
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP, size=(ANCHO_TEXTO, 90))
        _agregar(s, self.texto)
        _fila_botones(panel, s, [(wx.ID_CANCEL, "Cancelar")])
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        panel.SetSizer(s)
        s.Fit(self)
        self.texto.SetFocus()

    def _tecla(self, evento):
        if evento.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if sys.platform == "win32" and ctypes_tecla_apretada(self.vk):
                self.EndModal(wx.ID_OK)
            return  # Enter solo no confirma
        evento.Skip()


def ctypes_tecla_apretada(vk):
    import ctypes

    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def pedir_permiso_carpeta(padre, motivo, nombre_tecla="Control derecho", vk=0xA3):
    """Para la ventana de configuración: True si la persona confirmó su identidad."""
    hwnd = padre.GetHandle() if padre is not None else None
    r = permiso_sistema.confirmar(motivo, hwnd)
    if r == permiso_sistema.OK:
        return True
    if r == permiso_sistema.SIN_CONTRASENA:
        with ConfirmarSinContrasena(padre, motivo, nombre_tecla, vk) as d:
            return d.ShowModal() == wx.ID_OK
    if r == permiso_sistema.INCORRECTA:
        wx.MessageBox("No se pudo confirmar. Si usaste el PIN, prueba con la contraseña de tu cuenta.",
                      "No se dio el permiso", wx.OK | wx.ICON_WARNING, padre)
    elif r == permiso_sistema.NO_DISPONIBLE:
        wx.MessageBox("No pude abrir la ventana de contraseña del sistema. No se dio el permiso.",
                      "No se dio el permiso", wx.OK | wx.ICON_WARNING, padre)
    return False
