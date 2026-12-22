@echo off
rem ===================================================================
rem  Iniciar_Kiosco.bat - abre la app en modo kiosco (equipo tactil del parque).
rem  Debe estar en la carpeta Cliente (junto a Interfaz.py). Ver KIOSCO.md.
rem  Si la app se cae por un error, se vuelve a abrir. Si el personal la cierra
rem  desde el panel ("Cerrar aplicacion"), no se vuelve a abrir.
rem  Para que arranque con Windows: Win+R, escribir  shell:startup  y poner ahi
rem  un acceso directo a este archivo (Propiedades - Ejecutar: Minimizada).
rem ===================================================================
title Centro de Avistamiento de Aves - modo kiosco
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
:inicio
"%PY%" Interfaz.py --kiosco
if %errorlevel%==0 exit /b 0
echo.
echo [AVISO] La app se cerro por un error. Se vuelve a abrir en 5 segundos...
timeout /t 5 /nobreak >nul
goto inicio
