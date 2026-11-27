@echo off
REM Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
chcp 65001 >nul
title Project FreeJarvis
cd /d "%~dp0"

py -3 --version >nul 2>nul
if %errorlevel%==0 (
  py -3 -m jarvis %*
  goto ende
)
python --version >nul 2>nul
if %errorlevel%==0 (
  python -m jarvis %*
  goto ende
)
echo.
echo   Python wurde nicht gefunden.
echo   Bitte Python 3.8 oder neuer von https://www.python.org installieren
echo   und beim Installieren den Haken bei "Add python.exe to PATH" setzen.
echo.

:ende
echo.
echo   Jarvis wurde beendet.
pause
