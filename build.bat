@echo off
title Voicez Nova - Build
cd /d "%~dp0"

echo ==============================
echo  Building Voicez Nova
echo ==============================
echo.

:: Step 1: Install PyInstaller if not present
echo [1/3] Verificando PyInstaller...
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo   Instalando PyInstaller...
    pip install pyinstaller --quiet
)
echo   OK
echo.

:: Step 2: Build executable
echo [2/3] Compilando ejecutable...
if exist dist rmdir /s /q dist
pyinstaller --onefile --windowed --icon="nova-voice-AY3VKs1Z.ico" --name "VoicezNova" --add-data "nova-voice-AY3VKs1Z.ico;." --hidden-import "win32com" --hidden-import "pythoncom" --hidden-import "win32com.client" --hidden-import "pywin32" "voicez_nova.py"
if %errorlevel% neq 0 (
    echo   ERROR: Fallo la compilacion.
    pause
    exit /b 1
)
echo   OK: Ejecutable creado en dist\VoicezNova.exe
echo.

:: Step 3: Build installer (requires Inno Setup)
echo [3/3] Compilando instalador...
set "ISCC="
for /f "tokens=*" %%a in ('dir /s /b "C:\Program Files\Inno Setup*\iscc.exe" "C:\Program Files (x86)\Inno Setup*\iscc.exe" 2^>nul') do set "ISCC=%%a"
if "%ISCC%"=="" (
    echo   Inno Setup no encontrado.
    echo   Descargalo e instalalo desde: https://jrsoftware.org/isdl.php
    echo   Luego ejecuta manualmente:
    echo     iscc VoicezNova.iss
) else (
    "%ISCC%" VoicezNova.iss
    if %errorlevel% neq 0 (
        echo   ERROR: Fallo la compilacion del instalador.
        pause
        exit /b 1
    )
    echo   OK: Instalador creado en la carpeta installer\
)
echo.

echo ==============================
echo  Build completado!
echo ==============================
pause
