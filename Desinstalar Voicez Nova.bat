@echo off
title Desinstalador Voicez Nova
cd /d "%~dp0"

:: Solicitar permisos de administrador
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Solicitando permisos de administrador...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Ejecutar desinstalador
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
