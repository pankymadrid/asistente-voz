# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Colores y tamaño de las ventanas.

- "kuruf" (de fábrica desde 0.2.8, pensado para baja visión): fondo morado muy
  oscuro, letras blancas (contraste de más de 7 a 1), campos negros con borde
  blanco y el foco con un borde amarillo grueso. Si Windows tiene el contraste
  alto activado, se respetan sus colores.
- "sistema": sigue a Windows. Si Windows usa alto contraste, no se toca nada.
  Si usa el modo oscuro para las aplicaciones, se usa la paleta oscura. Si no,
  los colores normales.
- "normal", "oscuro" (letras blancas) y "alto_contraste" se eligen a mano.

Letra (0.2.8): todas las ventanas usan letra grande, de 24 puntos por defecto
(se cambia en la configuración). Si una ventana no cabe en la pantalla, crece
hasta el borde y se puede desplazar; la letra nunca se achica.
"""

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

PALETAS = {
    # modo: (fondo, letras, fondo de los campos, letras de los campos)
    "kuruf": ((26, 8, 48), (255, 255, 255), (0, 0, 0), (255, 255, 255)),
    "oscuro": ((30, 30, 30), (255, 255, 255), (45, 45, 45), (255, 255, 255)),
    "alto_contraste": ((0, 0, 0), (255, 255, 255), (0, 0, 0), (255, 255, 0)),
}
COLOR_FOCO = (255, 215, 0)        # amarillo
COLOR_BORDE = (255, 255, 255)     # bordes y separadores blancos
GROSOR_FOCO = 5
LETRA_POR_DEFECTO = 24

# Lo fija configurar() al iniciar y al guardar la configuración.
opciones = {"letra": LETRA_POR_DEFECTO}


def configurar(config):
    """Lee el tamaño de letra de la configuración."""
    try:
        valor = config.get("general", "tamano_letra")
        opciones["letra"] = 0 if valor == "normal" else int(valor)
    except (KeyError, ValueError):
        opciones["letra"] = LETRA_POR_DEFECTO


def windows_alto_contraste():
    if sys.platform != "win32":
        return False
    from ctypes import wintypes

    class HIGHCONTRASTW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwFlags", wintypes.DWORD),
                    ("lpszDefaultScheme", wintypes.LPWSTR)]

    hc = HIGHCONTRASTW(ctypes.sizeof(HIGHCONTRASTW), 0, None)
    if not ctypes.windll.user32.SystemParametersInfoW(0x42, hc.cbSize, ctypes.byref(hc), 0):
        return False
    return bool(hc.dwFlags & 0x1)  # HCF_HIGHCONTRASTON


def windows_modo_oscuro():
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            valor, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return valor == 0
    except OSError:
        return False


def modo_efectivo(modo):
    """La paleta que se usa de verdad: None (colores de Windows), 'kuruf', 'oscuro' o
    'alto_contraste'. Con el contraste alto de Windows activado, siempre None."""
    if modo in ("sistema", "kuruf") and windows_alto_contraste():
        return None
    if modo == "sistema":
        return "oscuro" if windows_modo_oscuro() else None
    if modo in PALETAS:
        return modo
    return None


def contraste(color1, color2):
    """Relación de contraste WCAG entre dos colores (de 1 a 21)."""
    def luminancia(c):
        canales = []
        for v in c:
            v = v / 255
            canales.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        r, g, b = canales
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    l1, l2 = sorted((luminancia(color1), luminancia(color2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _es_campo(control):
    import wx

    return isinstance(control, (wx.TextCtrl, wx.ListBox, wx.Choice, wx.ComboBox, wx.CheckListBox,
                                wx.ListCtrl, wx.SpinCtrl))


def _agrandar_letra(control, puntos):
    import wx

    try:
        fuente = control.GetFont()
        if not fuente.IsOk():
            fuente = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        if fuente.GetPointSize() < puntos:
            fuente = wx.Font(fuente)
            fuente.SetPointSize(puntos)
            control.SetFont(fuente)
    except Exception:
        log.exception("No se pudo agrandar la letra")


def _reacomodar_texto(control, ancho):
    """Las etiquetas venían cortadas en líneas para letra chica: se vuelven a cortar."""
    try:
        original = getattr(control, "_texto_original", None)
        if original is None:
            original = control.GetLabel().replace("\n", " ")
            control._texto_original = original
        control.SetLabel(original)
        control.Wrap(ancho)
    except Exception:
        log.exception("No se pudo reacomodar el texto")


def _dibujar_bordes(panel, paleta):
    """Bordes blancos de los campos y borde amarillo grueso del control con foco."""
    import wx

    def pintar(evento):
        dc = wx.PaintDC(panel)
        try:
            foco = wx.Window.FindFocus()
            for hijo in panel.GetChildren():
                if not hijo.IsShown():
                    continue
                r = hijo.GetRect()
                if hijo is foco or (foco is not None and foco.GetParent() is hijo):
                    dc.SetPen(wx.Pen(wx.Colour(*COLOR_FOCO), GROSOR_FOCO))
                    dc.SetBrush(wx.TRANSPARENT_BRUSH)
                    m = GROSOR_FOCO // 2 + 2
                    dc.DrawRectangle(r.x - m, r.y - m, r.width + 2 * m, r.height + 2 * m)
                elif _es_campo(hijo) or isinstance(hijo, wx.Button):
                    dc.SetPen(wx.Pen(wx.Colour(*COLOR_BORDE), 1))
                    dc.SetBrush(wx.TRANSPARENT_BRUSH)
                    dc.DrawRectangle(r.x - 2, r.y - 2, r.width + 4, r.height + 4)
        except Exception:
            log.exception("No se pudo dibujar el foco")

    panel.Bind(wx.EVT_PAINT, pintar)


def _marcar_foco(ventana):
    """Al cambiar el foco, se vuelve a dibujar el borde amarillo."""
    import wx

    estado = {"antes": None}

    def al_enfocar(evento):
        evento.Skip()
        try:
            for w in (estado["antes"], wx.Window.FindFocus()):
                if w:
                    padre = w.GetParent()
                    if padre:
                        padre.Refresh()
                    if padre and padre.GetParent():
                        padre.GetParent().Refresh()
            estado["antes"] = wx.Window.FindFocus()
        except RuntimeError:
            estado["antes"] = None  # el control ya se destruyó
        except Exception:
            log.exception("No se pudo marcar el foco")

    ventana.Bind(wx.EVT_CHILD_FOCUS, al_enfocar)


def ancho_texto(ventana=None):
    """Ancho para cortar las etiquetas: el 80 % de la pantalla, hasta 1400 píxeles."""
    import wx

    return max(400, min(1400, int(wx.GetDisplaySize().width * 0.8)))


def ajustar_a_pantalla(ventana):
    """Si la ventana no cabe, se achica hasta el borde (con desplazamiento si lo tiene);
    la letra no cambia. También la centra."""
    import wx

    try:
        pantalla = wx.Display(max(0, wx.Display.GetFromWindow(ventana))).GetClientArea()
        ancho, alto = ventana.GetSize()
        maximo_ancho, maximo_alto = int(pantalla.width * 0.96), int(pantalla.height * 0.94)
        if ancho > maximo_ancho or alto > maximo_alto:
            ventana.SetMinSize((min(ventana.GetMinSize().width, maximo_ancho),
                                min(ventana.GetMinSize().height, maximo_alto)))
            ventana.SetSize((min(ancho, maximo_ancho), min(alto, maximo_alto)))
        ventana.CentreOnScreen()
    except Exception:
        log.exception("No se pudo ajustar la ventana a la pantalla")


def aplicar(ventana, modo, letra=None):
    """Pinta la ventana y todos sus controles con la paleta elegida, agranda la letra
    y marca el foco."""
    import wx

    puntos = opciones["letra"] if letra is None else letra
    paleta = PALETAS.get(modo_efectivo(modo))
    ancho = ancho_texto(ventana)
    colores = None
    if paleta is not None:
        colores = [wx.Colour(*c) for c in paleta]

    def pintar(control):
        if puntos:
            _agrandar_letra(control, puntos)
            if isinstance(control, wx.StaticText):
                _reacomodar_texto(control, ancho)
        if colores is not None:
            fondo, letras, fondo_campo, letras_campo = colores
            if _es_campo(control):
                control.SetBackgroundColour(fondo_campo)
                control.SetForegroundColour(letras_campo)
            else:
                control.SetBackgroundColour(fondo)
                control.SetForegroundColour(letras)
        if isinstance(control, (wx.Panel, wx.ScrolledWindow)) and colores is not None:
            _dibujar_bordes(control, paleta)
        for hijo in control.GetChildren():
            if isinstance(hijo, wx.TopLevelWindow):
                continue  # otra ventana: se pinta sola
            pintar(hijo)

    try:
        pintar(ventana)
        if colores is not None:
            _marcar_foco(ventana)
        if puntos:
            _rehacer_tamano(ventana)
        ventana.Refresh()
    except Exception:
        log.exception("No se pudo aplicar el estilo")


def _rehacer_tamano(ventana):
    """Con la letra grande, la ventana se vuelve a medir y se ajusta a la pantalla."""
    import wx

    sizer = ventana.GetSizer()
    if sizer is None:  # ventana con un solo panel que tiene el sizer
        paneles = [h for h in ventana.GetChildren() if isinstance(h, wx.Panel) and h.GetSizer()]
        if not paneles:
            return
        sizer = paneles[0].GetSizer()
    for hijo in ventana.GetChildren():
        if isinstance(hijo, wx.ScrolledWindow):
            interior = hijo.GetChildren()[0] if hijo.GetChildren() else None
            if interior is not None and interior.GetSizer() is not None:
                interior.GetSizer().Fit(interior)
                alto = min(interior.GetBestSize().height, int(wx.GetDisplaySize().height * 0.8))
                hijo.SetMinSize((interior.GetBestSize().width + 40, alto))
        elif isinstance(hijo, wx.Panel) and hijo.GetSizer() is not None:
            hijo.GetSizer().Layout()
    ventana.SetMinSize((-1, -1))
    sizer.Fit(ventana)
    ventana.Layout()
    ajustar_a_pantalla(ventana)
