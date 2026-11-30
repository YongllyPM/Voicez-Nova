$ErrorActionPreference = "Stop"
$AppDir = "C:\Program Files\Voicez Nova"
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ScriptPath = Join-Path $PSScriptRoot "voicez_nova.py"

Write-Host "==============================" -ForegroundColor Cyan
Write-Host "    Voicez Nova - Instalador   " -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host ""

# [1/4] Python
Write-Host "[1/4] Verificando Python..." -ForegroundColor Yellow
try {
    $null = Get-Command python -ErrorAction Stop
    $ver = & python -c "import sys; print(f'Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
    Write-Host "  OK: $ver" -ForegroundColor Green
} catch {
    Write-Host "  Python no encontrado. Descargando..." -ForegroundColor Yellow
    $url = "https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe"
    $inst = "$env:TEMP\python-3.12.0-amd64.exe"
    try {
        Invoke-WebRequest -Uri $url -OutFile $inst -UseBasicParsing
        Write-Host "  Instalando Python..." -ForegroundColor Yellow
        Start-Process -Wait -FilePath $inst -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0"
        $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
        $ver = & python -c "import sys; print(f'Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
        Write-Host "  OK: $ver instalado" -ForegroundColor Green
    } catch {
        Write-Host "  ERROR al instalar Python: $_" -ForegroundColor Red
        $null = Read-Host "Presione Enter para salir"
        exit
    }
}

# [2/4] Dependencias
Write-Host "[2/4] Instalando dependencias..." -ForegroundColor Yellow
try {
    & python -m pip install --upgrade pip --quiet 2>$null
    & python -m pip install pywin32 --quiet
    Write-Host "  OK: Dependencias instaladas" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: $_" -ForegroundColor Red
    $null = Read-Host "Presione Enter para salir"
    exit
}

# [3/4] App
Write-Host "[3/4] Instalando Voicez Nova..." -ForegroundColor Yellow
try {
    if (-not (Test-Path $AppDir)) { New-Item -ItemType Directory -Path $AppDir -Force | Out-Null }
    Copy-Item -Path $ScriptPath -Destination $AppDir -Force
    $UpdaterSrc = Join-Path $PSScriptRoot "updater.py"
    if (Test-Path $UpdaterSrc) { Copy-Item -Path $UpdaterSrc -Destination $AppDir -Force }
    $ThemeSrc = Join-Path $PSScriptRoot "ui_theme.py"
    if (Test-Path $ThemeSrc) { Copy-Item -Path $ThemeSrc -Destination $AppDir -Force }
    $IconSrc = Join-Path $PSScriptRoot "logo.ico"
    if (Test-Path $IconSrc) { Copy-Item -Path $IconSrc -Destination $AppDir -Force }

    $batContent = '@echo off' + [Environment]::NewLine + `
                  "cd /d `"$AppDir`"" + [Environment]::NewLine + `
                  'start "" pythonw voicez_nova.py'
    Set-Content -Path (Join-Path $AppDir "Voicez Nova.bat") -Value $batContent -Encoding ASCII

    $ws = New-Object -ComObject WScript.Shell
    $lnk = $ws.CreateShortcut([IO.Path]::Combine($DesktopPath, "Voicez Nova.lnk"))
    $lnk.TargetPath = Join-Path $AppDir "Voicez Nova.bat"
    $lnk.WorkingDirectory = $AppDir
    $lnk.Description = "Voicez Nova - Conversaciones multipersonaje"
    $iconPath = Join-Path $PSScriptRoot "logo.ico"
    if (Test-Path $iconPath) { $lnk.IconLocation = $iconPath }
    $lnk.Save()

    Write-Host "  OK: App instalada" -ForegroundColor Green
    Write-Host "  OK: Acceso directo en el Escritorio" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: $_" -ForegroundColor Red
    $null = Read-Host "Presione Enter para salir"
    exit
}

# [4/4] Final
Write-Host "[4/4] Finalizando..." -ForegroundColor Yellow
Write-Host "  Windows ya trae voces ingles (David, Zira)." -ForegroundColor Gray
Write-Host "  Para mas voces gratis: https://rhvoice.org/download/" -ForegroundColor Cyan
Write-Host ""
Write-Host "==============================" -ForegroundColor Green
Write-Host "  Instalacion completada!     " -ForegroundColor Green
Write-Host "==============================" -ForegroundColor Green
Write-Host ""
Write-Host "Usa el acceso directo en el Escritorio:" -ForegroundColor White
Write-Host "  Voicez Nova" -ForegroundColor Cyan
Write-Host ""

$launch = Read-Host "Abrir Voicez Nova ahora? (S/n)"
if ($launch -eq "" -or $launch -match "^(s|si|y|yes)$") {
    Start-Process (Join-Path $AppDir "Voicez Nova.bat")
}
cmd /c pause
