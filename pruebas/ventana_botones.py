# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Ventana de prueba propia para las pruebas de diálogos (0.2.10).

Se abre en otro proceso, SIN tomar el foco (no roba el teclado a nadie), con
los botones que se pasen. Escribe en la salida el botón que se apretó y se
cierra. Las pruebas aprietan los botones con UI Automation, nunca con teclas.

    python ventana_botones.py "Título" "Aceptar" "Cancelar" ...
"""

import sys

import wx


def main():
    titulo, nombres = sys.argv[1], sys.argv[2:]
    app = wx.App()
    marco = wx.Frame(None, title=titulo, style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_NO_TASKBAR)
    panel = wx.Panel(marco)
    caja = wx.BoxSizer(wx.VERTICAL)
    caja.Add(wx.StaticText(panel, label="Ventana de prueba de Kuruf"), 0, wx.ALL, 5)

    def apretado(nombre):
        print(f"APRETADO:{nombre}", flush=True)
        wx.CallAfter(marco.Destroy)

    for nombre in nombres:
        boton = wx.Button(panel, label=nombre)
        boton.Bind(wx.EVT_BUTTON, lambda e, n=nombre: apretado(n))
        caja.Add(boton, 0, wx.ALL, 5)
    panel.SetSizer(caja)
    marco.ShowWithoutActivating()
    print(f"LISTA:{marco.GetHandle()}", flush=True)
    wx.CallLater(30000, marco.Destroy)  # por si la prueba falla, se cierra sola
    app.MainLoop()


if __name__ == "__main__":
    main()
