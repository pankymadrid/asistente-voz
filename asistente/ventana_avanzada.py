# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Ventana "Configuración avanzada": conexiones a servicios de información (0.2.6).

Ninguna viene conectada: cada una tiene su casilla "Activar", apagada por
defecto. Las que necesitan clave o contraseña la guardan cifrada (Administrador
de credenciales de Windows o llavero de Linux), igual que las claves de IA. En
la versión portable no se guardan claves, para no dejar nada en el computador.
"""

import logging

import wx

from . import colores, credenciales, descripciones
from . import configuracion as cfg
from .servicios import SERVICIOS
from .textos import t

log = logging.getLogger(__name__)

ANCHO = 520


class ConfiguracionAvanzada(wx.Dialog):
    def __init__(self, padre, config):
        super().__init__(padre, title=t("avanzada.titulo"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.config = config
        self.activas, self.campos, self.claves = {}, {}, {}
        contenedor = wx.ScrolledWindow(self, style=wx.VSCROLL)
        panel = wx.Panel(contenedor)
        s = wx.BoxSizer(wx.VERTICAL)
        self._texto(panel, s, t("avanzada.explicacion"))
        primero = None
        for clave, servicio in SERVICIOS.items():
            nombre = t(f"servicio.nombre_{clave}", servicio.nombre)
            estado = "" if servicio.funciona else " " + t("avanzada.preparada")
            casilla = wx.CheckBox(panel, label=t("avanzada.activar", nombre=nombre) + estado)
            casilla.SetValue(config.get("conexiones", f"{clave}_activa"))
            s.Add(casilla, 0, wx.TOP | wx.LEFT | wx.RIGHT, 10)
            primero = primero or casilla
            self.activas[clave] = casilla
            descripcion = t(f"servicio.descripcion_{clave}", servicio.descripcion)
            descripciones.describir(casilla, descripcion)  # 0.2.8: NVDA la lee junto a la casilla
            self._texto(panel, s, descripcion)
            for campo, etiqueta in servicio.campos:
                self._texto(panel, s, t(f"servicio.campo_{clave}_{campo}", etiqueta) + ":")
                control = wx.TextCtrl(panel, value=config.get("conexiones", f"{clave}_{campo}"))
                s.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
                self.campos[(clave, campo)] = control
            if servicio.clave_api:
                guardada = credenciales.hay("conexion", clave)
                etiqueta = t("avanzada.clave") + (" " + t("avanzada.clave_guardada") if guardada else "")
                self._texto(panel, s, etiqueta)
                control = wx.TextCtrl(panel, style=wx.TE_PASSWORD)
                s.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
                self.claves[clave] = control
        self._texto(panel, s, t("avanzada.cifradas"))
        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, t("boton.cancelar")))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 1, wx.EXPAND)
        contenedor.SetSizer(caja)
        contenedor.SetScrollRate(0, 20)
        alto = min(panel.GetBestSize().height, int(wx.GetDisplaySize().height * 0.85))
        contenedor.SetMinSize((panel.GetBestSize().width + 30, alto))
        exterior = wx.BoxSizer(wx.VERTICAL)
        exterior.Add(contenedor, 1, wx.EXPAND)
        self.SetSizer(exterior)
        exterior.Fit(self)
        colores.aplicar(self, config.get("general", "colores"))
        decir = getattr(padre, "_decir", None) or (lambda texto: None)  # la voz de la configuración
        descripciones.decir_al_enfocar(self, decir,
                                       lambda: descripciones.hay_que_decirlas(config))
        if primero is not None:
            primero.SetFocus()

    @staticmethod
    def _texto(panel, s, texto):
        e = wx.StaticText(panel, label=texto)
        e.Wrap(ANCHO)
        s.Add(e, 0, wx.TOP | wx.LEFT | wx.RIGHT, 6)
        return e

    def guardar_en(self, config):
        """Guarda las casillas y campos en config; las claves, cifradas y al momento."""
        for clave, casilla in self.activas.items():
            config.set("conexiones", f"{clave}_activa", casilla.GetValue())
        for (clave, campo), control in self.campos.items():
            config.set("conexiones", f"{clave}_{campo}", control.GetValue().strip())
        no_guardadas = []
        for clave, control in self.claves.items():
            secreto = control.GetValue().strip()
            if not secreto:
                continue
            if cfg.es_portable():
                no_guardadas.append(clave)
                continue
            try:
                credenciales.guardar("conexion", clave, secreto)
            except Exception:
                log.exception("No se pudo guardar la clave de %s", clave)
                no_guardadas.append(clave)
        if no_guardadas:
            wx.MessageBox(t("avanzada.no_guardada"), t("avanzada.titulo"), wx.OK | wx.ICON_WARNING, self)
