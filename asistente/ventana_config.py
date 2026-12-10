# Kuruf, asistente de voz accesible (nombre provisorio)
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

from . import colores, descripciones
from . import configuracion as cfg
from . import microfono, textos
from . import nombres_dispositivos as nd
from .configuracion import ORDENES
from .escuchar import listar_microfonos
from .sonidos import AVISOS
from .textos import t
from .voz import elegir_voz, listar_voces_sapi

log = logging.getLogger(__name__)

TEXTO_MIC_PREDETERMINADO = "Micrófono predeterminado de Windows"
COLOR_PUNTO = {"apagado": (128, 128, 128), "nada": (128, 128, 128),
               "bajo": (230, 180, 0), "bien": (0, 190, 60)}


def _bitmap_punto(estado):
    """Punto de 14 píxeles: gris (sin sonido), amarillo (bajo) o verde (bien)."""
    bmp = wx.Bitmap(14, 14)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)))
    dc.Clear()
    color = wx.Colour(*COLOR_PUNTO[estado])
    dc.SetBrush(wx.Brush(color))
    dc.SetPen(wx.Pen(color))
    dc.DrawCircle(7, 7, 6)
    dc.SelectObject(wx.NullBitmap)
    return bmp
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


def _colores_del_padre(dialogo, padre):
    """0.2.8: las ventanas que se abren desde la configuración usan sus colores y su letra."""
    config = getattr(padre, "config", None) or getattr(getattr(padre, "GetParent", lambda: None)(), "config", None)
    try:
        colores.aplicar(dialogo, config.get("general", "colores") if config else "kuruf")
    except Exception:
        log.exception("No se pudieron aplicar los colores")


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
        aceptar = wx.Button(panel, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, t("boton.cancelar")))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        _colores_del_padre(self, padre)  # 0.2.8: mismo diseño que la configuración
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
        aceptar = wx.Button(panel, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, t("boton.cancelar")))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        _colores_del_padre(self, padre)  # 0.2.8: mismo diseño que la configuración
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
        aceptar = wx.Button(panel, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, t("boton.cancelar")))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        panel.SetSizer(s)
        s.Fit(self)
        _colores_del_padre(self, padre)  # 0.2.8: mismo diseño que la configuración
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


class ConfigTemporal:
    """Lee de la configuración, pero guarda los cambios aparte hasta aplicar()."""

    def __init__(self, config):
        self.config = config
        self.cambios = {}

    def get(self, seccion, clave):
        if (seccion, clave) in self.cambios:
            return self.cambios[(seccion, clave)]
        return self.config.get(seccion, clave)

    def set(self, seccion, clave, valor):
        self.cambios[(seccion, clave)] = valor

    def guardar(self):
        pass  # se guarda junto con la configuración

    def aplicar(self, config):
        for (seccion, clave), valor in self.cambios.items():
            config.set(seccion, clave, valor)


class VentanaConfiguracion(wx.Dialog):
    def __init__(self, padre, config, sonidos=None, voz=None, donaciones=None, agenda=None,
                 al_desinstalar=None, nucleo=None, al_tutorial=None):
        super().__init__(padre, title=t("config.titulo"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.config = config
        self.sonidos = sonidos
        self.voz = voz
        self.donaciones = donaciones
        self.agenda = agenda
        self.al_desinstalar = al_desinstalar
        self.nucleo = nucleo
        self.al_tutorial = al_tutorial
        self._saludo = config.get("general", "saludo")
        self._despedidas = config.get("general", "despedidas")
        self._temporal = ConfigTemporal(config)  # cambios de las ventanas secundarias
        self._medidores = {}
        self._puntos = {}
        self._estado_puntos = {}
        self._prueba = None
        self._tono = None
        self._detenida = False   # 0.2.8: True al cerrar; nada pendiente se ejecuta después
        self._pendientes = set()
        self._pruebas = set()
        self._voz_propia = config.get("voz", "voz_propia")
        self._velocidad = config.get("voz", "velocidad")
        self._nombres = config.nombres()
        self._carpetas = config.get("carpetas", "extra")
        self._chasquidos = {a: config.get("sonidos", f"chasquidos_{a}") for a in AVISOS}
        contenedor = wx.ScrolledWindow(self)
        panel = self.panel = wx.Panel(contenedor)
        s = wx.BoxSizer(wx.VERTICAL)

        # 1. Iniciar al encender.
        self.iniciar = _agregar(s, wx.CheckBox(panel, label=t("config.iniciar")))
        self.iniciar.SetValue(config.get("general", "iniciar_al_encender"))
        self._d(self.iniciar, "iniciar")
        if cfg.es_portable():
            # Versión portable: no se escribe nada en el registro del computador prestado.
            self.iniciar.SetValue(False)
            self.iniciar.Disable()
            _etiqueta(panel, s, t("config.portable_inicio"))

        # Nuevo en 0.2.4: idioma y tutorial.
        self.idioma = _choice(panel, s, t("config.idioma"), cfg.IDIOMAS)
        _elegir(self.idioma, config.get("general", "idioma"))
        self._d(self.idioma, "idioma")
        self.no_mostrar_tutorial = _agregar(s, wx.CheckBox(panel, label=t("config.no_mostrar_tutorial")))
        self.no_mostrar_tutorial.SetValue(not config.get("tutorial", "mostrar_al_iniciar"))
        self._d(self.no_mostrar_tutorial, "no_mostrar_tutorial")
        b = _agregar(s, wx.Button(panel, label=t("config.ver_tutorial")))
        b.Bind(wx.EVT_BUTTON, self._ver_tutorial)
        self._d(b, "ver_tutorial")

        # 2. Tecla para hablar.
        self.tecla = _choice(panel, s, t("config.tecla"), textos.opciones("teclas", cfg.TECLAS))
        _elegir(self.tecla, config.get("teclado", "tecla"))
        self._d(self.tecla, "tecla")
        self.doble = _choice(panel, s, t("config.doble"), textos.opciones("doble", cfg.DOBLE_TOQUE_TEXTO))
        _elegir(self.doble, config.get("teclado", "doble_toque"))
        self._d(self.doble, "doble")

        # 3. Micrófono.
        try:
            mics = listar_microfonos()
        except Exception:
            log.exception("No se pudieron listar los micrófonos")
            mics = []
        mics = [m for m in mics if "sound mapper" not in m.lower()]  # 0.2.8: ya está "predeterminado"
        actual = config.get("microfono", "nombre")
        if actual and actual not in mics:
            mics.append(actual)
        # 0.2.8: nombres simples y numerados ("2, micrófono USB"); el técnico va en la descripción.
        simples = {tec: f"{n}, {nombre}" for n, nombre, tec in
                   nd.nombres_simples(mics, nd.ENTRADA, textos.actual(), nd.Apodos())}
        # Un botón de opción por micrófono, con un punto al lado que se ilumina al captar sonido.
        _etiqueta(panel, s, t("config.microfono"))
        self.mics = {}
        for i, nombre in enumerate([""] + mics):
            fila = wx.BoxSizer(wx.HORIZONTAL)
            punto = wx.StaticBitmap(panel, bitmap=_bitmap_punto("apagado"))
            radio = wx.RadioButton(panel, label=simples.get(nombre) or t("config.mic_predeterminado"),
                                   style=wx.RB_GROUP if i == 0 else 0)
            descripciones.describir(radio, t("desc.mic_radio", tecnico=nombre) if nombre
                                    else t("desc.mic_predeterminado"))
            radio.SetValue(nombre == actual)
            radio.Bind(wx.EVT_RADIOBUTTON, self._mic_cambiado)
            fila.Add(punto, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
            fila.Add(radio, 1, wx.ALIGN_CENTER_VERTICAL)
            s.Add(fila, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            self.mics[nombre] = radio
            self._puntos[nombre] = punto
        if not any(r.GetValue() for r in self.mics.values()):
            self.mics[""].SetValue(True)
        self.aviso_hablado = _agregar(s, wx.CheckBox(
            panel, label=t("config.aviso_hablado")))
        self.aviso_hablado.SetValue(config.get("microfono", "aviso_hablado"))
        self._d(self.aviso_hablado, "aviso_hablado")
        fila = wx.BoxSizer(wx.HORIZONTAL)
        b = wx.Button(panel, label=t("config.comprobar"))
        b.Bind(wx.EVT_BUTTON, lambda e: self._prueba_hablada())
        self._d(b, "comprobar")
        fila.Add(b, 0, wx.RIGHT, 16)
        b = wx.Button(panel, label=t("config.escucharse"))
        b.Bind(wx.EVT_BUTTON, self._escucharse)
        self._d(b, "escucharse")
        fila.Add(b)
        s.Add(fila, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.tono = _agregar(s, wx.CheckBox(
            panel, label=t("config.tono")))
        self.tono.SetValue(config.get("microfono", "tono"))
        self._d(self.tono, "tono")
        # 0.2.10: bajar el volumen de los demás programas mientras Kuruf escucha.
        self.atenuar = _agregar(s, wx.CheckBox(panel, label=t("config.atenuar")))
        self.atenuar.SetValue(config.get("sonido", "atenuar"))
        self._d(self.atenuar, "atenuar")
        self.atenuar_porcentaje = _choice(panel, s, t("config.atenuar_porcentaje"),
                                          textos.opciones("atenuar", cfg.ATENUAR_PORCENTAJE))
        _elegir(self.atenuar_porcentaje, config.get("sonido", "atenuar_porcentaje"))
        self._d(self.atenuar_porcentaje, "atenuar_porcentaje")

        # 4. Voz.
        self.motor = _choice(panel, s, t("config.voz"), textos.opciones("motores", cfg.MOTORES))
        _elegir(self.motor, config.get("voz", "motor"))
        self._d(self.motor, "voz")
        b = _agregar(s, wx.Button(panel, label=t("config.voz_avanzada")))
        b.Bind(wx.EVT_BUTTON, self._voz_avanzada)
        self._d(b, "voz_avanzada")

        # 5. Sonidos de aviso.
        self.banco = _choice(panel, s, t("config.sonidos"), textos.opciones("bancos", cfg.BANCOS))
        _elegir(self.banco, config.get("sonidos", "banco"))
        self._d(self.banco, "sonidos")
        b = _agregar(s, wx.Button(panel, label=t("config.probar_sonidos")))
        b.Bind(wx.EVT_BUTTON, self._probar_sonidos)
        self._d(b, "probar_sonidos")
        b = _agregar(s, wx.Button(panel, label=t("config.combinaciones")))
        b.Bind(wx.EVT_BUTTON, self._combinaciones)
        self._d(b, "combinaciones")
        # 0.2.8: sonidos identificables, con la lista para aprenderlos.
        self.identificables = _agregar(s, wx.CheckBox(panel, label=t("config.identificables")))
        self.identificables.SetValue(config.get("sonidos", "identificables"))
        self._d(self.identificables, "identificables")
        from .sonidos import IDENTIFICABLES

        _etiqueta(panel, s, t("config.lista_sonidos"))
        self._claves_sonidos = list(IDENTIFICABLES)
        self.lista_sonidos = _agregar(s, wx.ListBox(
            panel, choices=[t(f"sonidoid.{c}") for c in self._claves_sonidos], size=(-1, 220)))
        self.lista_sonidos.Bind(wx.EVT_LISTBOX, self._sonido_elegido)
        self._d(self.lista_sonidos, "lista_sonidos")

        # 6. IA por internet (preparado para más adelante). Desde 0.2.3, en su propia ventana,
        #    con la lista de servicios y la clave cifrada.
        b = _agregar(s, wx.Button(panel, label=t("config.ia")))
        b.Bind(wx.EVT_BUTTON, self._conexion_ia)
        self._d(b, "ia")

        # 7. Órdenes y nombres propios.
        b = _agregar(s, wx.Button(panel, label=t("config.editar_ordenes")))
        b.Bind(wx.EVT_BUTTON, self._editar_ordenes)
        self._d(b, "editar_ordenes")
        b = _agregar(s, wx.Button(panel, label=t("config.nombres")))
        b.Bind(wx.EVT_BUTTON, self._editar_nombres)
        self._d(b, "nombres")
        b = _agregar(s, wx.Button(panel, label=t("config.carpetas")))
        b.Bind(wx.EVT_BUTTON, self._editar_carpetas)
        self._d(b, "carpetas")

        # 8. Forma de confirmar.
        self.confirmar = _choice(panel, s, t("config.confirmar"), textos.opciones("confirmacion", cfg.CONFIRMACION))
        _elegir(self.confirmar, config.get("ordenes", "confirmacion"))
        self._d(self.confirmar, "confirmar")

        # Nuevo en 0.2.6: dictado en casillas, buscador de internet y configuración avanzada.
        self.dictado_sin_confirmar = _agregar(s, wx.CheckBox(panel, label=t("config.dictado_sin_confirmar")))
        self.dictado_sin_confirmar.SetValue(config.get("dictado", "sin_confirmar"))
        self._d(self.dictado_sin_confirmar, "dictado_sin_confirmar")
        self.buscador = _choice(panel, s, t("config.buscador"), cfg.BUSCADORES)
        _elegir(self.buscador, config.get("internet", "buscador"))
        self._d(self.buscador, "buscador")
        b = _agregar(s, wx.Button(panel, label=t("config.avanzada")))
        b.Bind(wx.EVT_BUTTON, self._config_avanzada)
        self._d(b, "avanzada")

        # 0.2.8: consola para órdenes escritas.
        self.autocorrector = _agregar(s, wx.CheckBox(panel, label=t("config.autocorrector")))
        self.autocorrector.SetValue(config.get("consola", "autocorrector"))
        self._d(self.autocorrector, "autocorrector")
        self.eco = _choice(panel, s, t("config.eco_palabras"), textos.opciones("eco", cfg.ECO_PALABRAS))
        _elegir(self.eco, config.get("consola", "eco_palabras"))
        self._d(self.eco, "eco_palabras")

        # 9. Colores de las ventanas (se aplican al volver a abrir la ventana).
        self.colores = _choice(panel, s, t("config.colores"), textos.opciones("colores", cfg.COLORES))
        _elegir(self.colores, config.get("general", "colores"))
        self._d(self.colores, "colores")
        self.letra = _choice(panel, s, t("config.letra"), textos.opciones("letra", cfg.TAMANOS_LETRA))
        _elegir(self.letra, config.get("general", "tamano_letra"))
        self._d(self.letra, "letra")
        self.decir_descripciones = _agregar(s, wx.CheckBox(panel, label=t("config.decir_descripciones")))
        self.decir_descripciones.SetValue(config.get("general", "decir_descripciones"))
        self._d(self.decir_descripciones, "decir_descripciones")

        # 0.2.10: equipos de pocos recursos.
        _etiqueta(panel, s, t("config.rendimiento"))
        self.liviano = _agregar(s, wx.CheckBox(panel, label=t("config.liviano")))
        self.liviano.SetValue(config.get("rendimiento", "liviano"))
        self._d(self.liviano, "liviano")
        self.mantener_reconocimiento = _agregar(s, wx.CheckBox(panel, label=t("config.mantener_reconocimiento")))
        self.mantener_reconocimiento.SetValue(config.get("rendimiento", "mantener_reconocimiento"))
        self._d(self.mantener_reconocimiento, "mantener_reconocimiento")

        # 0.2.8: actualizaciones.
        _etiqueta(panel, s, t("config.actualizaciones"))
        self.actualizar_solo = _agregar(s, wx.CheckBox(panel, label=t("config.actualizar_solo")))
        self.actualizar_solo.SetValue(config.get("actualizaciones", "automaticas"))
        self._d(self.actualizar_solo, "actualizar_solo")
        self.actualizar_prueba = _agregar(s, wx.CheckBox(panel, label=t("config.actualizar_prueba")))
        self.actualizar_prueba.SetValue(config.get("actualizaciones", "prueba"))
        self._d(self.actualizar_prueba, "actualizar_prueba")
        b = _agregar(s, wx.Button(panel, label=t("config.buscar_actualizaciones")))
        b.Bind(wx.EVT_BUTTON, self._buscar_actualizaciones)
        self._d(b, "buscar_actualizaciones")

        # 10. Perfil: personal o compartido, y nombre.
        b = _agregar(s, wx.Button(panel, label=t("config.perfil")))
        b.Bind(wx.EVT_BUTTON, self._perfil)
        self._d(b, "perfil")

        # 11. Donaciones, código de agradecimiento y registro voluntario.
        b = _agregar(s, wx.Button(panel, label=t("config.donaciones")))
        b.Bind(wx.EVT_BUTTON, self._donaciones)
        self._d(b, "donaciones")

        # Nuevo en 0.2.3: atajos, calendario y agenda, diccionario, y ayuda y contacto (F1).
        b = _agregar(s, wx.Button(panel, label=t("config.atajos")))
        b.Bind(wx.EVT_BUTTON, self._editar_atajos)
        self._d(b, "atajos")
        b = _agregar(s, wx.Button(panel, label=t("config.calendario")))
        b.Bind(wx.EVT_BUTTON, self._calendario_agenda)
        self._d(b, "calendario")
        b = _agregar(s, wx.Button(panel, label=t("config.diccionario")))
        b.Bind(wx.EVT_BUTTON, self._diccionario_ventana)
        self._d(b, "diccionario")
        b = _agregar(s, wx.Button(panel, label=t("config.ayuda")))
        b.Bind(wx.EVT_BUTTON, self._ayuda_contacto)
        self._d(b, "ayuda")
        # Nuevo en 0.2.4: desinstalar directo (la misma función que en Ayuda y contacto).
        b = _agregar(s, wx.Button(panel, label=t("config.desinstalar")))
        b.Bind(wx.EVT_BUTTON, self._desinstalar)
        self._d(b, "desinstalar")
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)

        botones = wx.StdDialogButtonSizer()
        aceptar = wx.Button(panel, wx.ID_OK, t("boton.aceptar"))
        aceptar.SetDefault()
        botones.AddButton(aceptar)
        botones.AddButton(wx.Button(panel, wx.ID_CANCEL, t("boton.cancelar")))
        botones.Realize()
        s.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 8)

        self._perfil_tipo = config.get("perfil", "tipo_equipo")
        self._perfil_nombre = config.get("perfil", "nombre")
        # La ventana es larga: se puede desplazar si no cabe en la pantalla.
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
        self.SetMinSize(self.GetSize())
        colores.aplicar(self, config.get("general", "colores"))
        descripciones.decir_al_enfocar(self, self._decir, lambda: descripciones.hay_que_decirlas(self.config))
        self._temporizador = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._actualizar_puntos, self._temporizador)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self.iniciar.SetFocus()

    # -------------------------------------------------------- micrófono

    def empezar_medidores(self):
        """Abre cada micrófono para que su punto se ilumine (solo con la ventana visible).
        0.2.10: en modo liviano no se abren (el micrófono se abre solo al comprobarlo)."""
        if self._detenida or self.config.get("rendimiento", "liviano"):
            return
        for nombre in self.mics:
            try:
                m = microfono.Medidor(nombre)
                if m.abrir():
                    self._medidores[nombre] = m
            except Exception:
                log.exception("No se pudo abrir el medidor de %r", nombre)
        self._temporizador.Start(100)

    def _llamar_luego(self, ms, funcion, *args):
        """wx.CallLater que se cancela solo al cerrar la ventana (0.2.8)."""
        def segura():
            self._pendientes.discard(llamada)
            if self._detenida:
                return
            try:
                funcion(*args)
            except Exception:
                log.exception("Error en la ventana de configuración")
        llamada = wx.CallLater(ms, segura)
        self._pendientes.add(llamada)
        return llamada

    def detener(self):
        """0.2.8: apaga los medidores, el tono y las pruebas pendientes ANTES de destruir la
        ventana. Antes quedaba una prueba del micrófono pendiente que se ejecutaba con la
        ventana ya destruida y Windows cerraba Kuruf (corrupción de memoria 0xc0000374)."""
        if self._detenida:
            return
        self._detenida = True
        try:
            self._temporizador.Stop()
        except Exception:
            log.exception("No se pudo detener el temporizador")
        for llamada in list(self._pendientes):
            try:
                llamada.Stop()
            except Exception:
                pass
        self._pendientes.clear()
        self._subir_volumen()
        if self._tono is not None:
            self._tono.cerrar()
            self._tono = None
        for m in self._medidores.values():
            m.cerrar()
        self._medidores.clear()

    def Destroy(self):
        self.detener()
        return super().Destroy()

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self:
            self.detener()
        evento.Skip()

    def _actualizar_puntos(self, evento):
        if self._detenida:
            return
        for nombre, punto in self._puntos.items():
            m = self._medidores.get(nombre)
            estado = microfono.clasificar(m.nivel) if m else "apagado"
            if self._estado_puntos.get(nombre) != estado:
                self._estado_puntos[nombre] = estado
                punto.SetBitmap(_bitmap_punto(estado))

    def mic_elegido(self):
        for nombre, radio in self.mics.items():
            if radio.GetValue():
                return nombre
        return ""

    def _decir(self, texto):
        if self.voz is not None:
            self.voz.decir(texto, recordar=False)

    def _mic_cambiado(self, evento):
        if self.aviso_hablado.GetValue():
            if self._prueba is not None:
                self._prueba.Stop()
            # Espera un poco: si la persona sigue moviéndose con las flechas, no prueba cada uno.
            self._prueba = self._llamar_luego(900, self._prueba_hablada)

    def _prueba_hablada(self):
        """Habla unos segundos y el asistente dice si te escucha bien."""
        if self._detenida:
            return
        # Una prueba nueva cancela la anterior (antes se encimaban al moverse rápido).
        for llamada in list(self._pruebas):
            llamada.Stop()
            self._pendientes.discard(llamada)
        self._pruebas.clear()
        if self._tono is not None:
            self._tono.cerrar()
            self._tono = None
        nombre = self.mic_elegido()
        medidor = self._medidores.get(nombre)
        if medidor is None:
            medidor = microfono.Medidor(nombre)
            if not medidor.abrir():
                self._decir(microfono.TEXTO_NADA)
                return
            self._medidores[nombre] = medidor
        medidor.reiniciar_maximo()
        self._decir(t("config.mic_habla"))

        def empezar():
            # 0.2.8: mientras Kuruf hablaba, ¿el micrófono captó mucho? Es eco o ruido.
            eco = microfono.clasificar(medidor.maximo) == "bien" and medidor.maximo > microfono.NIVEL_ECO
            if eco:
                self._decir(t("config.mic_eco"))
            medidor.reiniciar_maximo()
            if self.tono.GetValue():
                self._tono = microfono.Tono(medidor)
                self._tono.abrir()
            self._bajar_volumen()  # 0.2.10: los demás programas bajan mientras se prueba
            self._pruebas.add(self._llamar_luego(3000, terminar))

        def terminar():
            if self._tono is not None:
                self._tono.cerrar()
                self._tono = None
            self._subir_volumen()
            self._decir(microfono.FRASES[microfono.clasificar(medidor.maximo)])

        self._pruebas.add(self._llamar_luego(1800, empezar))

    def _bajar_volumen(self):
        if not getattr(self, "_volumen_bajado", False):
            from . import atenuar

            self._volumen_bajado = True
            atenuar.global_().bajar()

    def _subir_volumen(self):
        if getattr(self, "_volumen_bajado", False):
            from . import atenuar

            self._volumen_bajado = False
            atenuar.global_().subir()

    def _escucharse(self, evento):
        nombre = self.mic_elegido()
        self._decir("Durante cinco segundos vas a escucharte por los audífonos. Usa audífonos "
                    "para que no se acople.")

        def listo(error):
            wx.CallAfter(self._decir, error or "Fin de la prueba.")

        self._llamar_luego(3500, lambda: microfono.en_hilo(microfono.escucharse, nombre, 5.0,
                                                          al_terminar=listo))

    # -------------------------------------------------------- botones

    def _d(self, control, clave):
        """0.2.8: descripción breve de la opción (la lee NVDA después del nombre)."""
        descripciones.describir_clave(control, clave)

    def _sonido_elegido(self, evento):
        """Al moverse por la lista de sonidos: suena y se dice qué significa."""
        i = self.lista_sonidos.GetSelection()
        if i == wx.NOT_FOUND or self.sonidos is None:
            return
        try:
            self.sonidos.tocar(self._claves_sonidos[i], banco="identificables")
        except Exception:
            log.exception("No se pudo tocar el sonido")
        if descripciones.hay_que_decirlas(self.config):  # sin lector, Kuruf dice qué significa
            self._decir(self.lista_sonidos.GetString(i))

    def _buscar_actualizaciones(self, evento):
        from . import actualizaciones

        if self.nucleo is None:
            return
        self._decir(t("actualizar.buscando"))
        actualizaciones.buscar_y_ofrecer(self.nucleo, manual=True)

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
        from .ventanas_extra import pedir_permiso_carpeta
        from .teclado import VK_TECLAS

        tecla = self.config.get("teclado", "tecla")

        def agregar(padre):
            ruta = _pedir_carpeta(padre)
            if ruta and pedir_permiso_carpeta(padre, f"Vas a permitir la carpeta {ruta}.",
                                              cfg.TECLAS[tecla], VK_TECLAS[tecla]):
                return ruta
            return None

        with EditorLista(self, "Carpetas permitidas extra",
                         "&Carpetas donde el asistente puede actuar sin preguntar (además de las personales). "
                         "Para agregar una se pide la contraseña del equipo:",
                         self._carpetas, agregar) as d:
            if d.ShowModal() == wx.ID_OK:
                self._carpetas = d.elementos()

    def _perfil(self, evento):
        from .ventanas_extra import Perfil

        with Perfil(self, self.config, saludo=self._saludo, despedidas=self._despedidas) as d:
            if d.ShowModal() == wx.ID_OK:
                self._perfil_tipo = "personal" if d.personal.GetValue() else "compartido"
                self._perfil_nombre = d.nombre.GetValue().strip() if d.personal.GetValue() else ""
                self._saludo = d.saludo.GetValue()
                self._despedidas = d.despedidas.GetValue()

    # -------------------------------------------------------- nuevo en 0.2.3

    def _tecla(self, evento):
        if evento.GetKeyCode() == wx.WXK_F1:
            self._ayuda_contacto(None)
            return
        evento.Skip()

    # Las ventanas secundarias leen y escriben en self._temporal: sus cambios se
    # guardan en config.ini recién al aceptar la configuración (Cancelar los descarta).
    # Excepciones: las claves de IA y los eventos de la agenda se guardan al momento.

    def _conexion_ia(self, evento):
        from .ventanas_herramientas import ConexionIA

        with ConexionIA(self, self._temporal) as d:
            if d.ShowModal() == wx.ID_OK:
                d.guardar_en(self._temporal)

    def _config_avanzada(self, evento):
        from .ventana_avanzada import ConfiguracionAvanzada

        with ConfiguracionAvanzada(self, self._temporal) as d:
            if d.ShowModal() == wx.ID_OK:
                d.guardar_en(self._temporal)

    def _editar_atajos(self, evento):
        from .ventanas_herramientas import Atajos

        with Atajos(self, self._temporal, cfg.TECLAS[_valor(self.tecla)]) as d:
            if d.ShowModal() == wx.ID_OK:
                d.guardar_en(self._temporal)

    def _calendario_agenda(self, evento):
        from .agenda import Agenda
        from .ventanas_herramientas import CalendarioYAgenda

        with CalendarioYAgenda(self, self._temporal, self.agenda or Agenda()) as d:
            if d.ShowModal() == wx.ID_OK:
                d.guardar_en(self._temporal)

    def _diccionario_ventana(self, evento):
        from .ventanas_herramientas import Diccionario

        with Diccionario(self, self._temporal, al_decir=lambda t: wx.CallAfter(self._decir, t)) as d:
            if d.ShowModal() == wx.ID_OK:
                d.guardar_en(self._temporal)

    def _ayuda_contacto(self, evento):
        from .ventanas_herramientas import AyudaContacto

        def desinstalar(mensaje=None):
            if self.IsModal():
                self.EndModal(wx.ID_CANCEL)
            if self.al_desinstalar:
                self.al_desinstalar(mensaje)

        with AyudaContacto(self, self.config, self.donaciones, al_desinstalar=desinstalar,
                           nucleo=self.nucleo, al_tutorial=self._ver_tutorial_desde_ayuda) as d:
            d.ShowModal()

    def _ver_tutorial_desde_ayuda(self):
        self._ver_tutorial(None)

    def _ver_tutorial(self, evento):
        """Abre el tutorial. La casilla "No volver a mostrar" de esta ventana manda: se
        guarda al aceptar la configuración."""
        from .ventanas_herramientas import Tutorial

        self._temporal.set("tutorial", "mostrar_al_iniciar", not self.no_mostrar_tutorial.GetValue())
        with Tutorial(self, self._temporal, self.nucleo, guardar=False) as d:
            d.leer_en_voz_alta()
            d.ShowModal()
            self.no_mostrar_tutorial.SetValue(d.no_mostrar.GetValue())

    def _desinstalar(self, evento):
        from .ventanas_herramientas import desinstalar

        def seguir(mensaje=None):
            if self.IsModal():
                self.EndModal(wx.ID_CANCEL)
            if self.al_desinstalar:
                self.al_desinstalar(mensaje)

        desinstalar(self, self.config, self.nucleo, seguir)

    def _donaciones(self, evento):
        from .donaciones import Donaciones
        from .ventanas_extra import OpcionesDonacion

        with OpcionesDonacion(self, self.donaciones or Donaciones(self.config)) as d:
            d.ShowModal()

    # -------------------------------------------------------- guardar

    def guardar_en(self, config):
        config.set("general", "iniciar_al_encender", self.iniciar.GetValue() and not cfg.es_portable())
        config.set("general", "idioma", _valor(self.idioma))
        config.set("teclado", "tecla", _valor(self.tecla))
        config.set("teclado", "doble_toque", _valor(self.doble))
        config.set("microfono", "nombre", self.mic_elegido())
        config.set("microfono", "aviso_hablado", self.aviso_hablado.GetValue())
        config.set("microfono", "tono", self.tono.GetValue())
        config.set("general", "colores", _valor(self.colores))
        if self._perfil_tipo:
            config.set("perfil", "tipo_equipo", self._perfil_tipo)
        config.set("perfil", "nombre", self._perfil_nombre if self._perfil_tipo == "personal" else "")
        config.set("voz", "motor", _valor(self.motor))
        config.set("voz", "voz_propia", self._voz_propia)
        config.set("voz", "velocidad", self._velocidad)
        config.set("sonidos", "banco", _valor(self.banco))
        config.set("ordenes", "confirmacion", _valor(self.confirmar))
        config.set("dictado", "sin_confirmar", self.dictado_sin_confirmar.GetValue())
        # 0.2.8
        config.set("general", "tamano_letra", _valor(self.letra))
        config.set("general", "decir_descripciones", self.decir_descripciones.GetValue())
        config.set("consola", "autocorrector", self.autocorrector.GetValue())
        config.set("consola", "eco_palabras", _valor(self.eco))
        config.set("sonidos", "identificables", self.identificables.GetValue())
        config.set("actualizaciones", "automaticas", self.actualizar_solo.GetValue())
        config.set("actualizaciones", "prueba", self.actualizar_prueba.GetValue())
        config.set("internet", "buscador", _valor(self.buscador))
        # 0.2.10
        config.set("sonido", "atenuar", self.atenuar.GetValue())
        config.set("sonido", "atenuar_porcentaje", _valor(self.atenuar_porcentaje))
        config.set("rendimiento", "liviano", self.liviano.GetValue())
        config.set("rendimiento", "mantener_reconocimiento", self.mantener_reconocimiento.GetValue())
        config.set("general", "saludo", self._saludo)
        config.set("general", "despedidas", self._despedidas)
        self._temporal.aplicar(config)  # IA, atajos, calendario y agenda, diccionario
        config.set("tutorial", "mostrar_al_iniciar", not self.no_mostrar_tutorial.GetValue())
        config.set("carpetas", "extra", self._carpetas)
        for aviso, cantidad in self._chasquidos.items():
            config.set("sonidos", f"chasquidos_{aviso}", cantidad)
        config.set_nombres(self._nombres)
