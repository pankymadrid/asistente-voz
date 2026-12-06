@echo off
REM Asistente de voz accesible
REM Copyright (C) 2026 Punky y colaboradores
REM Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantia.
REM Abre el asistente en modo texto: se escriben las ordenes en vez de hablar.
REM Para confirmar una pregunta escribe "ok"; para cancelar escribe "cancelar".
title Asistente de voz - modo texto
cd /d "%~dp0"
".venv\Scripts\python.exe" -m asistente --texto %*
if errorlevel 1 pause
