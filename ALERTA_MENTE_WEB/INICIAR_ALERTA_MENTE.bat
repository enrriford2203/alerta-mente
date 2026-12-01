@echo off
chcp 65001 >nul
title ALERTA-MENTE LOCAL
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)
if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno de Python...
  %PY% -m venv .venv
  if errorlevel 1 goto error
)
echo Instalando componentes necesarios...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Abriendo ALERTA-MENTE LOCAL...
echo En esta PC: http://127.0.0.1:5000
echo En otros dispositivos de la misma Wi-Fi usa http://IP-DE-ESTA-PC:5000
start "" http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py
goto fin
:error
echo Error. Verifica que Python 3.10 o superior este instalado y agregado al PATH.
pause
:fin
