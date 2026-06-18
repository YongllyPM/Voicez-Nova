@echo off
title Instalador Voicez Nova
cd /d "%~dp0"

:: Verificar si somos administradores
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Solicitando permisos de administrador...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Ejecutar el instalador
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
