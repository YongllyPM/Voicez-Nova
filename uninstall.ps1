$AppDir = "C:\Program Files\Voicez Nova"
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$StartMenuPath = [Environment]::GetFolderPath("Programs")
$DesktopLink = Join-Path $DesktopPath "Voicez Nova.lnk"
$StartMenuLink = Join-Path $StartMenuPath "Voicez Nova.lnk"

Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  Desinstalador Voicez Nova   " -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Se eliminara:" -ForegroundColor Yellow
Write-Host "  - $AppDir" -ForegroundColor Gray
Write-Host "  - Acceso directo del Escritorio" -ForegroundColor Gray
Write-Host "  - Acceso directo del Menu Inicio" -ForegroundColor Gray
Write-Host ""
Write-Host "Se conservara:" -ForegroundColor Green
Write-Host "  - Archivos en la carpeta actual" -ForegroundColor Green
Write-Host "  - Python y librerias instaladas" -ForegroundColor Green
Write-Host "  - Voces instaladas" -ForegroundColor Green
Write-Host ""

$confirm = Read-Host "Desinstalar Voicez Nova? (S/n)"
if ($confirm -ne "" -and $confirm -notmatch "^(s|si|y|yes)$") {
    Write-Host "Cancelado."
    cmd /c pause
    exit
}

Write-Host ""
Write-Host "Eliminando archivos..." -ForegroundColor Yellow

if (Test-Path $AppDir) {
    Remove-Item -Path $AppDir -Recurse -Force
    Write-Host "  OK: Eliminado $AppDir" -ForegroundColor Green
}

if (Test-Path $DesktopLink) {
    Remove-Item -Path $DesktopLink -Force
    Write-Host "  OK: Acceso directo del Escritorio eliminado" -ForegroundColor Green
}

if (Test-Path $StartMenuLink) {
    Remove-Item -Path $StartMenuLink -Force
    Write-Host "  OK: Acceso directo del Menu Inicio eliminado" -ForegroundColor Green
}

Write-Host ""
Write-Host "==============================" -ForegroundColor Green
Write-Host "  Desinstalacion completada!  " -ForegroundColor Green
Write-Host "==============================" -ForegroundColor Green
Write-Host ""
Write-Host "Los archivos de instalacion en esta carpeta se conservaron." -ForegroundColor White
Write-Host 'Para reinstalar, ejecuta "Instalar Voicez Nova.bat" de nuevo.' -ForegroundColor Cyan
Write-Host ""
cmd /c pause
