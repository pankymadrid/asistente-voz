@echo off
REM Kuruf, asistente de voz accesible
REM Copyright (C) 2026 Punky y colaboradores
REM Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantia.
REM Solo para Punky: crea un codigo de agradecimiento y lo copia al portapapeles.
title Crear codigo de agradecimiento
cd /d "%~dp0.."
".venv\Scripts\python.exe" herramientas\codigos_agradecimiento.py %*
pause
