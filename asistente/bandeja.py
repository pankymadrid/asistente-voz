# Kuruf, asistente de voz accesible (nombre provisorio)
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

from . import NOMBRE, VERSION, atajos, icono_tema, inicio_automatico, lectores, textos, tutorial
from . import configuracion as cfg
from . import ventanas_herramientas as herramientas
from .configuracion import DOBLE_TOQUE, carpeta_datos
from .textos import t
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
ID_TUTORIAL = wx.NewIdRef()
ESPERA_SALUDO_MS = 60000  # el tutorial al iniciar espera el saludo hasta un minuto


REVISAR_TEMA_MS = 3000  # cada cuánto se revisa si cambió el tema de Windows (0.2.5)
REVISAR_TEMA_LIVIANO_MS = 15000  # 0.2.10: en modo liviano, cada 15 segundos


def intervalo_tema(config):
    """0.2.10: cada cuánto se revisa el tema y el lector de pantalla."""
    try:
        return REVISAR_TEMA_LIVIANO_MS if config.get("rendimiento", "liviano") else REVISAR_TEMA_MS
    except Exception:
        return REVISAR_TEMA_MS


def _dibujar_k():
    """Respaldo si falta la carpeta iconos: una K negra sobre blanco, dibujada aquí."""
    bmp = wx.Bitmap(32, 32, 32)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(255, 255, 255)))
    dc.Clear()
    dc.SetTextForeground(wx.Colour(0, 0, 0))
    dc.SetFont(wx.Font(20, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
    ancho, alto = dc.GetTextExtent("K")
    dc.DrawText("K", (32 - ancho) // 2, (32 - alto) // 2)
    dc.SelectObject(wx.NullBitmap)
    icono = wx.Icon()
    icono.CopyFromBitmap(bmp)
    return icono


def crear_icono(archivo=None):
    """Ícono de la bandeja (0.2.5): la K blanca o negra según el tema de Windows."""
    archivo = archivo or icono_tema.archivo_actual()
    try:
        if archivo.exists():
            paquete = wx.IconBundle(str(archivo), wx.BITMAP_TYPE_ICO)
            lado = icono_tema.tamano_bandeja()
            icono = paquete.GetIcon(wx.Size(lado, lado), wx.IconBundle.FALLBACK_NEAREST_LARGER)
            if icono.IsOk():
                return icono
    except Exception:
        log.exception("No se pudo cargar el ícono %s", archivo)
    return _dibujar_k()


def activar_ventana_x11(ventana):
    """0.2.11: en Linux (X11) pide al gestor de ventanas que la ponga adelante con el foco."""
    import shutil
    import subprocess

    try:
        xid = ventana.GetHandle()
    except RuntimeError:
        return False
    if not xid or not shutil.which("wmctrl"):
        return False
    try:
        subprocess.run(["wmctrl", "-i", "-a", f"0x{xid:08x}"], timeout=3,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def ventana_activa_x11():
    """0.2.11: el número de la ventana activa en X11, o None."""
    try:
        from Xlib import X, display

        d = display.Display()
        try:
            activa = d.screen().root.get_full_property(d.intern_atom("_NET_ACTIVE_WINDOW"), X.AnyPropertyType)
            return activa.value[0] if activa and activa.value else None
        finally:
            d.close()
    except Exception:
        return None


def traer_al_frente(ventana, foco=None, intento=0):
    """Pone la ventana adelante, con el foco del teclado, aunque el asistente esté en
    segundo plano y otro programa esté al frente (0.2.9: ver foco.py). 'foco' es el
    control que debe quedar con el foco (por ejemplo la casilla de la consola)."""
    from . import foco as modulo_foco

    try:
        if not ventana:
            return
        if ventana.IsIconized():
            ventana.Iconize(False)
        ventana.Raise()
    except RuntimeError:
        return  # la ventana ya se cerró
    if sys.platform != "win32":
        activar_ventana_x11(ventana)  # 0.2.11: al frente y con el foco, también desde atrás
        if foco:
            foco.SetFocus()
        return
    hwnd = ventana.GetHandle()
    paso = modulo_foco.forzar_primer_plano(hwnd)
    if foco:
        try:
            foco.SetFocus()
        except RuntimeError:
            pass
    if paso is None and intento < 3:
        log.warning("La ventana %r no pasó al frente; reintento", ventana.GetTitle())
        wx.CallLater(150, traer_al_frente, ventana, foco, intento + 1)
        return
    log.info("Ventana al frente: %r (%s)", ventana.GetTitle(), paso or "Windows no lo permitió")


class IconoBandeja(wx.adv.TaskBarIcon):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.archivo_icono = icono_tema.archivo_actual()
        self.SetIcon(crear_icono(self.archivo_icono), f"{NOMBRE} {VERSION}")
        # 0.2.5: si cambia el tema (claro, oscuro o alto contraste), cambia la K.
        self.reloj_tema = wx.Timer()
        self.reloj_tema.Bind(wx.EVT_TIMER, self.revisar_tema)
        self.reloj_tema.Start(intervalo_tema(app.nucleo.config))
        self.Bind(wx.adv.EVT_TASKBAR_LEFT_DCLICK, lambda e: app.abrir_configuracion())
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_configuracion(), id=ID_CONFIG)
        self.Bind(wx.EVT_MENU, lambda e: app.nucleo.enviar("texto", "ayuda"), id=ID_AYUDA)
        self.Bind(wx.EVT_MENU, lambda e: app.nucleo.enviar("tecla", "cerrar"), id=ID_SALIR)
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_consola(), id=ID_CONSOLA)
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_ayuda(), id=ID_CONTACTO)
        self.Bind(wx.EVT_MENU, lambda e: app.abrir_tutorial(), id=ID_TUTORIAL)

    def revisar_tema(self, evento=None):
        try:  # 0.2.8: también si hay lector de pantalla (para Control derecho + L)
            detector = self.app.nucleo.detector
            if detector is not None:
                detector.hay_lector = lectores.lector_activo()
        except Exception:
            log.exception("No se pudo revisar el lector de pantalla")
        try:
            archivo = icono_tema.archivo_actual()
            if archivo != self.archivo_icono:
                log.info("Cambió el tema de Windows: ícono %s", archivo.name)
                self.archivo_icono = archivo
                self.SetIcon(crear_icono(archivo), f"{NOMBRE} {VERSION}")
        except Exception:
            log.exception("No se pudo revisar el tema")

    def CreatePopupMenu(self):
        menu = wx.Menu()
        menu.Append(ID_CONFIG, t("bandeja.configuracion"))
        menu.Append(ID_AYUDA, t("bandeja.que_decir"))
        menu.Append(ID_TUTORIAL, t("bandeja.tutorial"))
        menu.Append(ID_CONSOLA, t("bandeja.consola"))
        menu.Append(ID_CONTACTO, t("bandeja.ayuda"))
        menu.AppendSeparator()
        menu.Append(ID_SALIR, t("bandeja.salir"))
        return menu


class AppAsistente(wx.App):
    def __init__(self, nucleo, tutorial=False, primera_vez_portable=False):
        self.nucleo = nucleo
        self.tutorial_pedido = tutorial              # --tutorial: lo abre el instalador al terminar
        self.primera_vez_portable = primera_vez_portable
        self._ventana = None
        self._consola = None
        self._tutorial = None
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
        n.al_abrir_tutorial = lambda: wx.CallAfter(self.abrir_tutorial)
        n.al_abrir_avanzada = lambda: wx.CallAfter(self.abrir_avanzada)  # 0.2.6
        n.al_cerrar_consola = self.cerrar_consola_si_esta_al_frente      # 0.2.8
        n.detector = Detector(VK_TECLAS[n.config.get("teclado", "tecla")],
                              DOBLE_TOQUE[n.config.get("teclado", "doble_toque")])
        n.detector.atajos = atajos.mapa(n.config)
        self.gancho = crear_gancho(n.detector, lambda a: n.enviar("tecla", a))
        # Al apagar o cerrar la sesión de Windows: decir la despedida.
        self.Bind(wx.EVT_QUERY_END_SESSION, self._fin_de_sesion)
        self.Bind(wx.EVT_END_SESSION, self._fin_de_sesion)
        try:
            if not cfg.es_portable():  # portable: nada en el llavero del computador
                herramientas.migrar_clave_ia(n.config)  # la clave sin cifrar de versiones anteriores
        except Exception:
            log.exception("No se pudo migrar la clave de la IA")
        self.revisar_instalacion()
        if not self.gancho.iniciar():
            n.enviar("decir", t("bandeja.sin_tecla"))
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
            if self.primera_vez_portable:
                self.elegir_idioma()  # pendrive: primero el idioma, hablando en los dos
            if primera_vez:
                self.ofrecer_lector()  # Linux sin lector de pantalla: ofrecer Orca
                self.primer_inicio()
            else:
                que = self.donaciones.que_mostrar()  # el primer día no se piden donaciones
                if que:
                    self.donaciones.mostrado(que)
                    self._modal(VentanaDonacion(self.marco, self.donaciones, que))
        except Exception:
            log.exception("Error en la bienvenida")
        self.tutorial_al_iniciar()
        wx.CallLater(30000, self.revisar_actualizaciones)  # 0.2.8: una vez al mes, si está activado

    def revisar_actualizaciones(self):
        from . import actualizaciones

        try:
            if actualizaciones.toca_revisar(self.nucleo.config):
                actualizaciones.buscar_y_ofrecer(self.nucleo)
        except Exception:
            log.exception("No se pudo revisar si hay actualizaciones")

    # ------------------------------------------------------ versión 0.2.4: idioma y tutorial

    def elegir_idioma(self):
        """Primer inicio de la versión portable: Español (1) o English (2)."""
        n = self.nucleo
        dialogo = herramientas.ElegirIdioma(self.marco, n.config.get("general", "idioma"))
        n.enviar("decir", herramientas.PREGUNTA_IDIOMA)
        self._modal(dialogo)
        idioma = dialogo.idioma
        n.config.set("general", "idioma", idioma)
        n.config.guardar()
        if idioma != textos.actual():
            n.cambiar_idioma(idioma)

    def tutorial_al_iniciar(self, esperado=0):
        """Cada vez que arranca (salvo que se marcó "No volver a mostrar"), o si el instalador
        lo pidió: abre el tutorial después del saludo, para no taparlo."""
        n = self.nucleo
        if not tutorial.debe_mostrar_al_iniciar(n.config, self.tutorial_pedido):
            return
        if not n.saludo_dicho.is_set() and esperado < ESPERA_SALUDO_MS:
            wx.CallLater(500, self.tutorial_al_iniciar, esperado + 500)
            return
        self.tutorial_pedido = False
        wx.CallLater(1500, self.abrir_tutorial)  # que alcance a decir el saludo

    def abrir_tutorial(self):
        if self._tutorial is not None:
            traer_al_frente(self._tutorial)
            return
        n = self.nucleo
        padre = self._ventana or self.marco
        self._tutorial = herramientas.Tutorial(padre, n.config, n)
        try:
            wx.CallAfter(traer_al_frente, self._tutorial)
            wx.CallAfter(self._tutorial.cuadros[0].SetFocus)
            self._tutorial.leer_en_voz_alta()
            self._tutorial.ShowModal()
        finally:
            self._tutorial.Destroy()
            self._tutorial = None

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
        n.enviar("decir", "Bienvenida a Kuruf, tu asistente de voz.")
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
        idioma_antes = n.config.get("general", "idioma")
        mic_antes = n.config.get("microfono", "nombre")
        try:
            self._ventana = VentanaConfiguracion(self.marco, n.config, n.sonidos, n.voz, self.donaciones,
                                                 agenda=n.agenda, al_desinstalar=self.salir_para_desinstalar,
                                                 nucleo=n, al_tutorial=self.abrir_tutorial)
        except Exception:
            log.exception("No se pudo abrir la configuración")
            n.enviar("decir", t("nucleo.error_seguir"))
            return
        ventana = self._ventana
        n.sonidos.tocar("abrir_ventana")
        try:
            # Cuando la ventana ya esté visible, ponerla adelante y el foco en la primera opción.
            wx.CallAfter(traer_al_frente, ventana)
            wx.CallAfter(ventana.iniciar.SetFocus)
            wx.CallAfter(ventana.empezar_medidores)
            aceptado = ventana.ShowModal() == wx.ID_OK
            ventana.detener()  # 0.2.8: medidores y pruebas apagados antes de seguir
            if aceptado:
                ventana.guardar_en(n.config)
                mensaje = t("bandeja.guardada")
                if not self.revisar_microfono(mic_antes):
                    mensaje = t("config.mic_fallo")
                n.config.guardar()
                if n.config.get("general", "idioma") != idioma_antes:
                    n.cambiar_idioma(n.config.get("general", "idioma"))
                self.aplicar_configuracion()
                n.enviar("decir", mensaje)
        except Exception:
            log.exception("Error en la ventana de configuración")
            n.enviar("decir", t("nucleo.error_seguir"))
        finally:
            try:
                ventana.Destroy()
            except Exception:
                log.exception("No se pudo cerrar la configuración")
            self._ventana = None
            n.sonidos.tocar("cerrar_ventana")

    def revisar_microfono(self, anterior):
        """0.2.8: si se eligió otro micrófono y no se puede abrir, vuelve al anterior.
        Devuelve False si tuvo que volver."""
        from . import microfono

        n = self.nucleo
        nuevo = n.config.get("microfono", "nombre")
        if nuevo == anterior:
            return True
        if microfono.se_puede_abrir(nuevo):
            log.info("Micrófono cambiado a %r", nuevo)
            return True
        log.warning("No se pudo abrir el micrófono %r; vuelvo a %r", nuevo, anterior)
        n.config.set("microfono", "nombre", anterior)
        return False

    def abrir_avanzada(self):
        """Nuevo en 0.2.6: "abre la configuración avanzada" (conexiones a servicios)."""
        from .ventana_avanzada import ConfiguracionAvanzada

        n = self.nucleo
        dialogo = ConfiguracionAvanzada(self._ventana or self.marco, n.config)
        try:
            wx.CallAfter(traer_al_frente, dialogo)
            if dialogo.ShowModal() == wx.ID_OK:
                dialogo.guardar_en(n.config)
                n.config.guardar()
                n.enviar("decir", t("bandeja.guardada"))
        finally:
            dialogo.Destroy()

    def aplicar_configuracion(self):
        n = self.nucleo
        n.detector.vk = VK_TECLAS[n.config.get("teclado", "tecla")]
        n.detector.doble_ms = DOBLE_TOQUE[n.config.get("teclado", "doble_toque")]
        n.detector.atajos = atajos.mapa(n.config)
        n.voz.aplicar_config()
        try:  # 0.2.10: reconocimiento bajo demanda o siempre cargado, y modo liviano
            n.aplicar_rendimiento()
            self.icono.reloj_tema.Start(intervalo_tema(n.config))
        except Exception:
            log.exception("No se pudo aplicar el modo liviano")
        from . import colores

        colores.configurar(n.config)
        if cfg.es_portable():
            return  # portable: nada en el registro del computador
        try:
            inicio_automatico.aplicar(n.config.get("general", "iniciar_al_encender"))
        except OSError:
            log.exception("No se pudo cambiar el inicio automático")
            n.enviar("decir", t("bandeja.sin_inicio"))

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
            traer_al_frente(self._consola, self._consola.orden)
            return
        self._consola = herramientas.Consola(self.marco, self.nucleo)
        self._consola.Bind(wx.EVT_WINDOW_DESTROY, self._consola_cerrada)
        self._consola.Show()
        traer_al_frente(self._consola, self._consola.orden)
        wx.CallAfter(traer_al_frente, self._consola, self._consola.orden)

    def cerrar_consola_si_esta_al_frente(self):
        """Control derecho + Escape con la consola al frente: se cierra solo la consola.
        (Se llama desde el hilo del núcleo.)"""
        consola = self._consola
        if consola is None:
            return False
        try:
            if sys.platform != "win32":  # 0.2.11
                if ventana_activa_x11() != consola.GetHandle():
                    return False
            elif ctypes.windll.user32.GetForegroundWindow() != consola.GetHandle():
                return False
        except Exception:
            return False
        wx.CallAfter(lambda: consola and consola.Close())
        return True

    def _consola_cerrada(self, evento):
        if evento.GetEventObject() is self._consola:
            self._consola = None
            try:  # 0.2.10: en modo liviano, el diccionario del autocorrector se suelta al cerrarla
                if self.nucleo.liviano():
                    self.nucleo._autocorrector = None
            except Exception:
                log.exception("No se pudo soltar el autocorrector")
        evento.Skip()

    def abrir_ayuda(self):
        n = self.nucleo
        dialogo = herramientas.AyudaContacto(self._ventana or self.marco, n.config, self.donaciones,
                                             al_desinstalar=self.salir_para_desinstalar, nucleo=n,
                                             al_tutorial=self.abrir_tutorial)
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

    def salir_para_desinstalar(self, mensaje=None):
        """El desinstalador pide que el asistente esté cerrado."""
        if self._ventana is not None and self._ventana.IsModal():
            self._ventana.EndModal(wx.ID_CANCEL)
        self.nucleo.enviar("decir", mensaje or t("desinstalar.cierro"))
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
        self.icono.reloj_tema.Stop()
        self.icono.RemoveIcon()
        self.icono.Destroy()
        self.marco.Destroy()
        self.ExitMainLoop()
