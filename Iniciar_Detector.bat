@echo off
rem ===================================================================
rem  Iniciar_Detector.bat - arranca Detector.py y lo vuelve a abrir si se cierra.
rem  Debe estar en la carpeta del proyecto (junto a Detector.py).
rem  Para que arranque con Windows: Win+R, escribir  shell:startup  y poner ahi
rem  un acceso directo a este archivo.
rem ===================================================================
title Detector de aves - Parque Angostura
cd /d "%~dp0"
:inicio
python Detector.py
echo.
echo [AVISO] El detector se cerro. Se vuelve a abrir en 10 segundos (Ctrl+C para salir)...
timeout /t 10 /nobreak >nul
goto inicio
