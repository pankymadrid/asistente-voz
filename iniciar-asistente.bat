@echo off
title Asistente de voz
cd /d "%~dp0"
".venv\Scripts\python.exe" asistente.py %*
if errorlevel 1 pause
