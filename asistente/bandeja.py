# Asistente de voz accesible
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Programa en segundo plano: ícono en el área de notificación, teclado global
y ventana de configuración."""

import ctypes
import logging
import sys

import wx
import wx.adv

import time

from . import NOMBRE, VERSION, atajos, inicio_automatico, lectores
from . import ventanas_herramientas as herramientas
from .configuracion import DOBLE_TOQUE, carpeta_datos
from .donaciones import Donaciones
from .teclado import VK_TECLAS, Detector, crear_gancho
from .ventana_config import VentanaConfiguracion
from .ventanas_extra import Perfil, VentanaDonacion

log = logging.getLogger(__name__)

ID_CONFIG = wx.NewIdRef()
ID_AYUDA = wx.NewIdRef()
ID_SALIR = wx.NewIdRef()
ID_CONSOLA = wx.NewIdRef()
ID_CONTACTO = wx.NewIdRef()


def crear_icono():
    """Dibuja el ícono: un círculo azul con una A blanca."""
    bmp = wx.Bitmap(32, 32, 32)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(0, 0, 0)))
    dc.Clear()
    dc.SetBrush(wx.Brush(wx.Colour(20, 90, 200)))
    dc.SetPen(wx.Pen(wx.Colour(20, 90, 200)))
    dc.DrawCircle(16, 16, 15)
    dc.SetTextForeground(wx.Colour(255, 255, 255))
    dc.SetFont(wx.Font(16, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
    ancho, alto = dc.GetTextExtent("A")
    dc.DrawText("A", (32 - ancho) // 2, (32 - alto) // 2)
    dc.SelectObject(wx.NullBitmap)
    bmp.SetMaskColour(wx.Colour(0, 0, 0))
    icono = wx.Icon()
    icono.CopyFromBitmap(bmp)
    return icono


def traer_al_frente(ventana):
    """Pone la ventana adelante aunque el asistente esté en segundo plano."""
    ventana.Raise()
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    hwnd = ventana.GetHandle()
    adelante = user32.GetForegroundWindow()
    hilo_adelante = user32.GetWindowThreadProcessId(adelante, None)
    hilo_propio = ctypes.windll.kernel32.GetCurrentThreadId()
    unidos = hilo_adelante != hilo_propio and user32.AttachThreadInput(hilo_propio, hilo_adelante, True)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    if unidos:
        user32.AttachThreadInput(hilo_propio, hilo_adelante, False)


class IconoBandeja(wx.adv.TaskBarIcon):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.SetIcon(crear_icono(), f"{NOMBRE} {VERSION}")
        self.Bind(wx.adv.EVT_TASKBAR_LEFT_DCLICK, lambda e: app.abrir_configuracion())
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_configuracion(), id=ID_CONFIG)
        self.Bind(wx.EVT_MENU, lambda e: app.nucleo.enviar("texto", "ayuda"), id=ID_AYUDA)
        self.Bind(wx.EVT_MENU, lambda e: app.nucleo.enviar("tecla", "cerrar"), id=ID_SALIR)
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_consola(), id=ID_CONSOLA)
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_ayuda(), id=ID_CONTACTO)

    def CreatePopupMenu(self):
        menu = wx.Menu()
        menu.Append(ID_CONFIG, "&Configuración...")
        menu.Append(ID_AYUDA, "&Qué puedo decir")
        menu.Append(ID_CONSOLA, "C&onsola para escribir órdenes...")
        menu.Append(ID_CONTACTO, "&Ayuda y contacto...")
        menu.AppendSeparator()
        menu.Append(ID_SALIR, "&Salir del asistente")
        return menu


class AppAsistente(wx.App):
    def __init__(self, nucleo):
        self.nucleo = nucleo
        self._ventana = None
        self._consola = None
        self._preguntando_cerrar = False
        self._sesion_terminada = False
        super().__init__(redirect=False)

    def OnInit(self):
        self.marco = wx.Frame(None, title=NOMBRE)  # oculto: solo para ser padre de las ventanas
        self.icono = IconoBandeja(self)
        n = self.nucleo
        n.al_salir = lambda: wx.CallAfter(self.salir)
        n.al_abrir_configuracion = lambda: wx.CallAfter(self.abrir_configuracion)
        n.al_abrir_consola = lambda: wx.CallAfter(self.abrir_consola)
        n.al_abrir_ayuda = lambda: wx.CallAfter(self.abrir_ayuda)
        n.al_preguntar_cerrar = lambda: wx.CallAfter(self.preguntar_cerrar)
        n.detector = Detector(VK_TECLAS[n.config.get("teclado", "tecla")],
                              DOBLE_TOQUE[n.config.get("teclado", "doble_toque")])
        n.detector.atajos = atajos.mapa(n.config)
        self.gancho = crear_gancho(n.detector, lambda a: n.enviar("tecla", a))
        # Al apagar o cerrar la sesión de Windows: decir la despedida.
        self.Bind(wx.EVT_QUERY_END_SESSION, self._fin_de_sesion)
        self.Bind(wx.EVT_END_SESSION, self._fin_de_sesion)
        try:
            herramientas.migrar_clave_ia(n.config)  # la clave sin cifrar de versiones anteriores
        except Exception:
            log.exception("No se pudo migrar la clave de la IA")
        self.revisar_instalacion()
        if not self.gancho.iniciar():
            n.enviar("decir", "Atención: no pude activar la tecla para hablar.")
        self.donaciones = Donaciones(n.config)
        primera_vez = not n.config.get("perfil", "tipo_equipo")
        n.iniciar()
        wx.CallAfter(self.al_iniciar, primera_vez)
        return True

    # ------------------------------------------------------ al iniciar

    def _modal(self, dialogo):
        wx.CallAfter(traer_al_frente, dialogo)
        try:
            return dialogo.ShowModal()
        finally:
            dialogo.Destroy()

    def al_iniciar(self, primera_vez):
        """Primer inicio (personal o compartido) y, si toca, la ventana de donaciones."""
        n = self.nucleo
        try:
            info = self.donaciones.revisar_codigo_instalador()
            if info:
                n.enviar("decir", "Gracias por tu apoyo. Tu código de agradecimiento quedó guardado.")
            if primera_vez:
                self.ofrecer_lector()  # Linux sin lector de pantalla: ofrecer Orca
                self.primer_inicio()
                return  # el primer día no se piden donaciones
            que = self.donaciones.que_mostrar()
            if que:
                self.donaciones.mostrado(que)
                self._modal(VentanaDonacion(self.marco, self.donaciones, que))
        except Exception:
            log.exception("Error en la bienvenida")

    def ofrecer_lector(self):
        """Primer inicio en Linux sin lector de pantalla: ofrecer activar Orca, antes de
        mostrar ventanas que sin lector no se podrían leer."""
        if not lectores.debe_ofrecer_orca():
            return
        n = self.nucleo
        n.enviar("decir", lectores.PREGUNTA_ORCA)
        dialogo = wx.MessageDialog(self.marco, lectores.PREGUNTA_ORCA, NOMBRE,
                                   wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION)
        dialogo.SetYesNoLabels("&Sí, activar Orca", "&No")
        if self._modal(dialogo) == wx.ID_YES:
            if lectores.activar_orca():
                n.enviar("decir", "Activé Orca. Desde ahora te leerá las ventanas.")
            else:
                n.enviar("decir", "No pude activar Orca.")

    def primer_inicio(self):
        n = self.nucleo
        n.enviar("decir", "Bienvenida al asistente de voz.")
        dialogo = Perfil(self.marco, n.config, primera_vez=True)
        wx.CallAfter(traer_al_frente, dialogo)
        try:
            if dialogo.ShowModal() == wx.ID_OK:
                dialogo.guardar_en(n.config)
                n.config.guardar()
                n.enviar("decir", n.saludo("Listo, ya puedes usarme."))
        finally:
            dialogo.Destroy()
        self.donaciones.que_mostrar()  # anota la fecha de instalación

    def abrir_configuracion(self):
        if self._ventana is not None:
            traer_al_frente(self._ventana)
            return
        n = self.nucleo
        self._ventana = VentanaConfiguracion(self.marco, n.config, n.sonidos, n.voz, self.donaciones,
                                             agenda=n.agenda, al_desinstalar=self.salir_para_desinstalar)
        try:
            # Cuando la ventana ya esté visible, ponerla adelante y el foco en la primera opción.
            wx.CallAfter(traer_al_frente, self._ventana)
            wx.CallAfter(self._ventana.iniciar.SetFocus)
            wx.CallAfter(self._ventana.empezar_medidores)
            if self._ventana.ShowModal() == wx.ID_OK:
                self._ventana.guardar_en(n.config)
                n.config.guardar()
                self.aplicar_configuracion()
                n.enviar("decir", "Configuración guardada.")
        finally:
            self._ventana.Destroy()
            self._ventana = None

    def aplicar_configuracion(self):
        n = self.nucleo
        n.detector.vk = VK_TECLAS[n.config.get("teclado", "tecla")]
        n.detector.doble_ms = DOBLE_TOQUE[n.config.get("teclado", "doble_toque")]
        n.detector.atajos = atajos.mapa(n.config)
        n.voz.aplicar_config()
        try:
            inicio_automatico.aplicar(n.config.get("general", "iniciar_al_encender"))
        except OSError:
            log.exception("No se pudo cambiar el inicio automático")
            n.enviar("decir", "No pude cambiar el inicio automático.")

    # ------------------------------------------------------ versión 0.2.3

    def revisar_instalacion(self):
        """El instalador deja instalacion.txt con "liviana" o "completa" (diccionario)."""
        archivo = carpeta_datos() / "instalacion.txt"
        try:
            tipo = archivo.read_text(encoding="utf-8-sig").strip().lower()
        except OSError:
            return
        n = self.nucleo
        if tipo in ("liviana", "completa"):
            n.config.set("diccionario", "instalacion", tipo)
            n.config.guardar()
            if tipo == "completa":
                n.enviar("decir", "Elegiste la instalación completa. El diccionario sin internet se prepara "
                                  "desde la configuración, en el botón Diccionario.")
        try:
            archivo.unlink()
        except OSError:
            log.warning("No se pudo borrar %s", archivo)

    def abrir_consola(self):
        if self._consola:
            traer_al_frente(self._consola)
            self._consola.orden.SetFocus()
            return
        self._consola = herramientas.Consola(self.marco, self.nucleo)
        self._consola.Bind(wx.EVT_WINDOW_DESTROY, self._consola_cerrada)
        self._consola.Show()
        wx.CallAfter(traer_al_frente, self._consola)
        wx.CallAfter(self._consola.orden.SetFocus)

    def _consola_cerrada(self, evento):
        if evento.GetEventObject() is self._consola:
            self._consola = None
        evento.Skip()

    def abrir_ayuda(self):
        n = self.nucleo
        dialogo = herramientas.AyudaContacto(self._ventana or self.marco, n.config, self.donaciones,
                                             al_desinstalar=self.salir_para_desinstalar)
        self._modal(dialogo)

    def preguntar_cerrar(self):
        if self._preguntando_cerrar:
            return
        self._preguntando_cerrar = True
        try:
            dialogo = herramientas.PreguntaCerrar(self._ventana or self.marco, self.nucleo.config)
            if self._modal(dialogo) == wx.ID_YES:
                self.nucleo.enviar("tecla", "cerrar")
        finally:
            self._preguntando_cerrar = False

    def salir_para_desinstalar(self):
        """El desinstalador pide que el asistente esté cerrado."""
        self.nucleo.enviar("decir", "Cierro el asistente para que se pueda desinstalar.")
        wx.CallLater(1500, self.salir)

    def _fin_de_sesion(self, evento):
        """Windows se apaga o se cierra la sesión: decir una despedida (si están activadas)."""
        if not self._sesion_terminada:
            self._sesion_terminada = True
            n = self.nucleo
            log.info("Windows termina la sesión")
            if n.config.get("general", "despedidas"):
                try:
                    n.voz.decir(n.despedida())
                    n.voz.esperar(3)
                    time.sleep(1.5)
                except Exception:
                    log.exception("No se pudo decir la despedida al apagar")
        evento.Skip()

    def salir(self):
        log.info("Cerrando el asistente")
        if self._consola:
            self._consola.Destroy()
        self.gancho.detener()
        self.nucleo.detener()
        self.nucleo.voz.esperar(3)
        self.icono.RemoveIcon()
        self.icono.Destroy()
        self.marco.Destroy()
        self.ExitMainLoop()
