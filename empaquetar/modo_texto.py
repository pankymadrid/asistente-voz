# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Arranque del modo texto en el programa instalado (Kuruf-texto.exe)."""

import sys

from asistente.principal import main

argumentos = sys.argv[1:]
main(argumentos if "--texto" in argumentos else ["--texto", *argumentos])
