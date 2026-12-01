@echo off
setlocal
cd /d "%~dp0"
title AUTOLEVELER PCB - Generar EXE

echo.
echo ============================================
echo   AUTOLEVELER PCB - GENERAR EXE
echo ============================================
echo.

if not exist "main.py" (
    echo ERROR: No se encuentra main.py en esta carpeta.
    pause
    exit /b 1
)

if not exist "assets\autoleveler_pcb.ico" (
    echo ERROR: Falta assets\autoleveler_pcb.ico.
    pause
    exit /b 1
)

if not exist "assets\splash_autoleveler_guardada.png" (
    echo ERROR: Falta assets\splash_autoleveler_guardada.png.
    pause
    exit /b 1
)
if not exist "assets\confirmacion_sonda.png" (
    echo ERROR: Falta assets\confirmacion_sonda.png.
    pause
    exit /b 1
)
if not exist "assets\mando_manual_neon.png" (
    echo ERROR: Falta assets\mando_manual_neon.png.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en PATH.
    pause
    exit /b 1
)

echo [1/3] Actualizando pip...
python -m pip install --upgrade pip
if errorlevel 1 goto error

echo.
echo [2/3] Instalando dependencias...
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto error

echo.
echo [3/3] Generando la carpeta ejecutable...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
python -m PyInstaller --noconfirm --clean --onedir --windowed --icon "assets\autoleveler_pcb.ico" --add-data "assets\confirmacion_sonda.png;assets" --add-data "assets\mando_manual_neon.png;assets" --add-data "assets\splash_autoleveler_guardada.png;assets" --name "AUTOLEVELER_PCB" main.py
if errorlevel 1 goto error

if not exist "dist\AUTOLEVELER_PCB\AUTOLEVELER_PCB.exe" (
    echo ERROR: No se encuentra el EXE generado.
    goto error
)

REM La aplicacion crea Muestreos al arrancar; este BAT no crea esa carpeta.

echo.
echo ============================================
echo   COMPILACION TERMINADA CORRECTAMENTE
echo ============================================
echo Ejecutable: dist\AUTOLEVELER_PCB\AUTOLEVELER_PCB.exe
echo.
pause
exit /b 0

:error
echo.
echo ERROR AL GENERAR EL EXE.
pause
exit /b 1
