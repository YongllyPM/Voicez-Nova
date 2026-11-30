@echo off
title Voicez Nova - Build
cd /d "%~dp0"

echo ==============================
echo  Building Voicez Nova
echo ==============================
echo.

where py >nul 2>&1
if %errorlevel%==0 (
    py -3.12 build.py %*
) else (
    python build.py %*
)

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Fallo la compilacion.
    pause
    exit /b 1
)

echo.
pause
