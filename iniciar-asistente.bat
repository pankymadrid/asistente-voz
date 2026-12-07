@echo off
REM Kuruf, asistente de voz accesible
REM Copyright (C) 2026 Punky y colaboradores
REM Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantia.
REM Abre el asistente en segundo plano, sin consola.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" iniciar.pyw
