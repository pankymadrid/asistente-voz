# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Ventana de configuración, hecha con wxPython (accesible con NVDA y Orca).

Reglas de accesibilidad:
- Solo controles estándar de Windows.
- Cada control tiene su etiqueta justo antes, con una letra para Alt.
- El orden del tabulador sigue el orden de las opciones.
- Enter acepta y Escape cancela.
"""

import logging
import subprocess
import sys

import wx

from . import configuracion as cfg
from .configuracion import ORDENES
from .escuchar import listar_microfonos
from .sonidos import AVISOS
from .voz import elegir_voz, listar_voces_sapi

log = logging.getLogger(__name__)

TEXTO_MIC_PREDETERMINADO = "Micrófono predeterminado de Windows"
TEXTO_VOZ_AUTOMATICA = "Voz predeterminada de Windows (si no es en español, la primera en español)"


def _etiqueta(padre, sizer, texto):
    etiqueta = wx.StaticText(padre, label=texto)
    etiqueta.Wrap(460)
    sizer.Add(etiqueta, 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)


def _agregar(sizer, control):
    sizer.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
    return control


def _choice(padre, sizer, texto, opciones):
    """Etiqueta + lista desplegable. 'opciones' es un dict valor -> texto."""
    _etiqueta(padre, sizer, texto)
    control = _agregar(sizer, wx.Choice(padre, choices=list(opciones.values())))
    control.valores = list(opciones.keys())
    return control


def _elegir(control, valor):
    if valor in control.valores:
        control.SetSelection(control.valores.index(valor))
    else:
        control.SetSelection(0)


def _valor(control):
    return control.valores[control.GetSelection()]


class VozAvanzada(wx.Dialog):
    """Opciones avanzadas de voz: elegir la voz instalada y la velocidad."""

    def __init__(self, padre, voz_actual, velocidad):
        super().__init__(padre, title="Opciones avanzadas de voz")
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        try:
            voces = listar_voces_sapi()
        except Exception:
            log.exception("No se pudieron listar las voces")
            voces = []
        self.voz = _choice(panel, s, "&Voz instalada en el sistema:",
                           {"": TEXTO_VOZ_AUTOMATICA, **dict(voces)})
        _elegir(self.voz, voz_actual)
        _etiqueta(panel, s, "Aparecen todas las voces instaladas en el sistema, gratuitas o compradas "
                            "aparte. El asistente no incluye voces de pago: usa las que tengas "
                            "instaladas con tu propia licencia.")
        _etiqueta(panel, s, "V&elocidad (de -10, lenta, a 10, rápida):")
        self.velocidad = _agregar(s, wx.Slider(panel, value=velocidad, minValue=-10, maxValue=10,
                                               style=wx.SL_HORIZONTAL | wx.SL_LABELS))
        probar = _agregar(s, wx.Button(panel, label="&Probar voz"))
        probar.Bind(wx.EVT_BUTTON, self._probar)
        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, "Aceptar")
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, "Cancelar"))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        self._sapi = None
        self.voz.SetFocus()

    def valores(self):
        return _valor(self.voz), self.velocidad.GetValue()

    def _probar(self, evento):
        try:
            import win32com.client

            self._sapi = win32com.client.Dispatch("SAPI.SpVoice")  # se guarda para que siga hablando
            elegir_voz(self._sapi, _valor(self.voz))
            self._sapi.Rate = self.velocidad.GetValue()
            self._sapi.Speak("Hola, así sueno con esta voz y esta velocidad.", 1 | 2)
        except Exception:
            log.exception("No se pudo probar la voz")


class CombinacionesChasquidos(wx.Dialog):
    """Cuántos chasquidos suena cada aviso. Al elegir, suena para probar."""

    def __init__(self, padre, actuales, sonidos=None):
        super().__init__(padre, title="Combinaciones de chasquidos")
        self.sonidos = sonidos
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _etiqueta(panel, s, "Elige cuántos chasquidos suena en cada caso. "
                            "Al cambiar una opción, suena para probarla.")
        self.opciones = {}
        for aviso, texto in AVISOS.items():
            control = _choice(panel, s, f"{texto}:", cfg.CANTIDAD_CHASQUIDOS)
            _elegir(control, actuales.get(aviso, cfg.CHASQUIDOS_POR_DEFECTO[aviso]))
            control.Bind(wx.EVT_CHOICE, self._probar)
            self.opciones[aviso] = control
        restablecer = _agregar(s, wx.Button(panel, label="&Restablecer los valores por defecto"))
        restablecer.Bind(wx.EVT_BUTTON, self._restablecer)
        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, "Aceptar")
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, "Cancelar"))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        self.opciones["empezar"].SetFocus()

    def valores(self):
        return {aviso: _valor(control) for aviso, control in self.opciones.items()}

    def _probar(self, evento):
        if self.sonidos is not None:
            self.sonidos.tocar_chasquidos(int(_valor(evento.GetEventObject())))

    def _restablecer(self, evento):
        for aviso, control in self.opciones.items():
            _elegir(control, cfg.CHASQUIDOS_POR_DEFECTO[aviso])


class EditorLista(wx.Dialog):
    """Lista simple con botones Agregar y Quitar."""

    def __init__(self, padre, titulo, etiqueta, elementos, agregar):
        super().__init__(padre, title=titulo)
        self._agregar = agregar
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        _etiqueta(panel, s, etiqueta)
        self.lista = _agregar(s, wx.ListBox(panel, choices=list(elementos), size=(480, 200)))
        if elementos:
            self.lista.SetSelection(0)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        b_agregar = wx.Button(panel, label="&Agregar...")
        b_quitar = wx.Button(panel, label="&Quitar")
        fila.Add(b_agregar, 0, wx.RIGHT, 8)
        fila.Add(b_quitar)
        s.Add(fila, 0, wx.ALL, 8)
        b_agregar.Bind(wx.EVT_BUTTON, self._al_agregar)
        b_quitar.Bind(wx.EVT_BUTTON, self._al_quitar)
        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, "Aceptar")
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, "Cancelar"))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        self.lista.SetFocus()

    def elementos(self):
        return list(self.lista.GetItems())

    def _al_agregar(self, evento):
        nuevo = self._agregar(self)
        if nuevo:
            self.lista.Append(nuevo)
            self.lista.SetSelection(self.lista.GetCount() - 1)
        self.lista.SetFocus()

    def _al_quitar(self, evento):
        i = self.lista.GetSelection()
        if i != wx.NOT_FOUND:
            self.lista.Delete(i)
            if self.lista.GetCount():
                self.lista.SetSelection(min(i, self.lista.GetCount() - 1))
        self.lista.SetFocus()


def _pedir_carpeta(padre):
    with wx.DirDialog(padre, "Elige la carpeta que el asistente puede usar") as d:
        if d.ShowModal() == wx.ID_OK:
            return d.GetPath()
    return None


def _pedir_nombre_propio(padre):
    with wx.TextEntryDialog(padre, "Nombre o nombres para decir (puedes poner varios separados por |):",
                            "Nuevo nombre propio") as d:
        if d.ShowModal() != wx.ID_OK or not d.GetValue().strip():
            return None
        nombre = d.GetValue().strip()
    with wx.SingleChoiceDialog(padre, "¿Qué abre ese nombre?", "Tipo",
                               ["Un programa o archivo", "Una carpeta"]) as d:
        if d.ShowModal() != wx.ID_OK:
            return None
        es_carpeta = d.GetSelection() == 1
    if es_carpeta:
        ruta = _pedir_carpeta(padre)
    else:
        with wx.FileDialog(padre, "Elige el programa o archivo",
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as d:
            ruta = d.GetPath() if d.ShowModal() == wx.ID_OK else None
    return f"{nombre} = {ruta}" if ruta else None


class VentanaConfiguracion(wx.Dialog):
    def __init__(self, padre, config, sonidos=None):
        super().__init__(padre, title="Configuración del asistente de voz",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.config = config
        self.sonidos = sonidos
        self._voz_propia = config.get("voz", "voz_propia")
        self._velocidad = config.get("voz", "velocidad")
        self._nombres = config.nombres()
        self._carpetas = config.get("carpetas", "extra")
        self._chasquidos = {a: config.get("sonidos", f"chasquidos_{a}") for a in AVISOS}
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)

        # 1. Iniciar al encender.
        self.iniciar = _agregar(s, wx.CheckBox(panel, label="&Iniciar el asistente al encender el computador"))
        self.iniciar.SetValue(config.get("general", "iniciar_al_encender"))

        # 2. Tecla para hablar.
        self.tecla = _choice(panel, s, "&Tecla para hablar (doble toque y mantener):", cfg.TECLAS)
        _elegir(self.tecla, config.get("teclado", "tecla"))
        self.doble = _choice(panel, s, "Velocidad del &doble toque:", cfg.DOBLE_TOQUE_TEXTO)
        _elegir(self.doble, config.get("teclado", "doble_toque"))

        # 3. Micrófono.
        try:
            mics = listar_microfonos()
        except Exception:
            log.exception("No se pudieron listar los micrófonos")
            mics = []
        actual = config.get("microfono", "nombre")
        if actual and actual not in mics:
            mics.append(actual)
        self.mic = _choice(panel, s, "&Micrófono:", {"": TEXTO_MIC_PREDETERMINADO, **{m: m for m in mics}})
        _elegir(self.mic, actual)

        # 4. Voz.
        self.motor = _choice(panel, s, "&Voz:", cfg.MOTORES)
        _elegir(self.motor, config.get("voz", "motor"))
        b = _agregar(s, wx.Button(panel, label="Opciones &avanzadas de voz..."))
        b.Bind(wx.EVT_BUTTON, self._voz_avanzada)

        # 5. Sonidos de aviso.
        self.banco = _choice(panel, s, "&Sonidos de aviso:", cfg.BANCOS)
        _elegir(self.banco, config.get("sonidos", "banco"))
        b = _agregar(s, wx.Button(panel, label="&Probar sonidos"))
        b.Bind(wx.EVT_BUTTON, self._probar_sonidos)
        b = _agregar(s, wx.Button(panel, label="Com&binaciones de chasquidos..."))
        b.Bind(wx.EVT_BUTTON, self._combinaciones)

        # 6. IA por internet (preparado para más adelante).
        self.ia = _choice(panel, s, "&Conectar una IA por internet (todavía no se usa):", cfg.PROVEEDORES_IA)
        _elegir(self.ia, config.get("ia", "proveedor"))
        _etiqueta(panel, s, "C&lave de la IA (se guarda sin cifrar en este equipo):")
        self.clave = _agregar(s, wx.TextCtrl(panel, value=config.get("ia", "clave"), style=wx.TE_PASSWORD))

        # 7. Órdenes y nombres propios.
        b = _agregar(s, wx.Button(panel, label="&Editar órdenes (se abre en el Bloc de notas)"))
        b.Bind(wx.EVT_BUTTON, self._editar_ordenes)
        b = _agregar(s, wx.Button(panel, label="&Nombres propios de programas y carpetas..."))
        b.Bind(wx.EVT_BUTTON, self._editar_nombres)
        b = _agregar(s, wx.Button(panel, label="Ca&rpetas permitidas extra..."))
        b.Bind(wx.EVT_BUTTON, self._editar_carpetas)

        # 8. Forma de confirmar.
        self.confirmar = _choice(panel, s, "&Forma de confirmar las órdenes:", cfg.CONFIRMACION)
        _elegir(self.confirmar, config.get("ordenes", "confirmacion"))

        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, "Aceptar")
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, "Cancelar"))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)

        panel.SetSizer(s)
        s.Fit(self)
        self.SetMinSize(self.GetSize())
        self.iniciar.SetFocus()

    # -------------------------------------------------------- botones

    def _voz_avanzada(self, evento):
        with VozAvanzada(self, self._voz_propia, self._velocidad) as d:
            if d.ShowModal() == wx.ID_OK:
                self._voz_propia, self._velocidad = d.valores()

    def _probar_sonidos(self, evento):
        sonidos = self.sonidos
        if sonidos is None:
            return
        import threading
        import time

        banco = _valor(self.banco)

        def tocar():
            if banco == "chasquidos":
                for cantidad in (1, 2, 3):
                    sonidos.tocar_chasquidos(cantidad)
                    time.sleep(0.7)
            else:
                for aviso in AVISOS:
                    sonidos.tocar(aviso, banco)
                    time.sleep(0.5)

        threading.Thread(target=tocar, daemon=True).start()

    def _combinaciones(self, evento):
        with CombinacionesChasquidos(self, self._chasquidos, self.sonidos) as d:
            if d.ShowModal() == wx.ID_OK:
                self._chasquidos = d.valores()

    def _editar_ordenes(self, evento):
        if sys.platform == "win32":
            subprocess.Popen(["notepad.exe", str(ORDENES)])
        else:
            subprocess.Popen(["xdg-open", str(ORDENES)])

    def _editar_nombres(self, evento):
        elementos = [f"{k} = {v}" for k, v in self._nombres.items()]
        with EditorLista(self, "Nombres propios", "&Nombres propios (nombre = programa o carpeta):",
                         elementos, _pedir_nombre_propio) as d:
            if d.ShowModal() == wx.ID_OK:
                nombres = {}
                for linea in d.elementos():
                    if "=" in linea:
                        k, v = linea.split("=", 1)
                        nombres[k.strip()] = v.strip()
                self._nombres = nombres

    def _editar_carpetas(self, evento):
        with EditorLista(self, "Carpetas permitidas extra",
                         "&Carpetas donde el asistente puede actuar sin preguntar (además de las personales):",
                         self._carpetas, _pedir_carpeta) as d:
            if d.ShowModal() == wx.ID_OK:
                self._carpetas = d.elementos()

    # -------------------------------------------------------- guardar

    def guardar_en(self, config):
        config.set("general", "iniciar_al_encender", self.iniciar.GetValue())
        config.set("teclado", "tecla", _valor(self.tecla))
        config.set("teclado", "doble_toque", _valor(self.doble))
        config.set("microfono", "nombre", _valor(self.mic))
        config.set("voz", "motor", _valor(self.motor))
        config.set("voz", "voz_propia", self._voz_propia)
        config.set("voz", "velocidad", self._velocidad)
        config.set("sonidos", "banco", _valor(self.banco))
        config.set("ia", "proveedor", _valor(self.ia))
        config.set("ia", "clave", self.clave.GetValue().strip())
        config.set("ordenes", "confirmacion", _valor(self.confirmar))
        config.set("carpetas", "extra", self._carpetas)
        for aviso, cantidad in self._chasquidos.items():
            config.set("sonidos", f"chasquidos_{aviso}", cantidad)
        config.set_nombres(self._nombres)
