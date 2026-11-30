"""Automatic updater for Voicez Nova using GitHub Releases."""

from dataclasses import dataclass
import ctypes
import ctypes.wintypes as wintypes
import hashlib
import json
import os
import platform
import re
import shutil
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import urllib.error
import urllib.request

import ui_theme as theme

APP_NAME = "Voicez Nova"
APP_VERSION = "1.0.2"
GITHUB_REPO = "YongllyPM/Voicez-Nova"
GITHUB_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases"

# Set to True once an update has been installed during this session. Prevents
# the app from offering the same update again until it is restarted.
UPDATE_APPLIED = False

_X86_RE = re.compile(
    r"(?<![a-z0-9])(?:x86|win32|32[-_]?bits?|i[36]86)(?![a-z0-9])|(?:[_-])32(?:\.exe)?$"
)
_X64_RE = re.compile(
    r"(?<![a-z0-9])(?:x64|amd64|win64|64[-_]?bits?|x86_64)(?![a-z0-9])|(?:[_-])64(?:\.exe)?$"
)
_VERSION_RE = re.compile(r"v?(\d+(?:\.\d+)+)")


class UpdateCancelledError(Exception):
    """Raised when the user cancels a download or elevation prompt."""


@dataclass
class UpdateInfo:
    """Metadata for a compatible update release and installer asset."""

    version: str
    tag_name: str
    release_name: str
    arch: str
    asset_name: str
    download_url: str
    size: int
    sha256: str | None
    release_notes: str
    html_url: str


def get_app_architecture() -> str:
    """Return 'x86' for 32-bit or 'x64' for 64-bit compatible updates."""
    is_64_process = struct.calcsize("P") * 8 == 64
    os_is_64 = (
        platform.machine().endswith("64")
        or bool(os.environ.get("PROCESSOR_ARCHITEW6432"))
        or os.environ.get("PROCESSOR_ARCHITECTURE", "").endswith("64")
    )
    if not os_is_64:
        return "x86"
    return "x64" if is_64_process else "x86"


def get_arch_display_name(arch: str) -> str:
    """Return a human-readable label for the architecture."""
    return "64-bit (x64)" if arch == "x64" else "32-bit (x86)"


def parse_version(text: str) -> tuple[int, ...] | None:
    """Extract numeric version tuple from a tag or release name."""
    if not text:
        return None
    match = _VERSION_RE.search(text)
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def compare_versions(v1: tuple[int, ...], v2: tuple[int, ...]) -> int:
    """Compare two version tuples, padding shorter tuples with zeros."""
    max_len = max(len(v1), len(v2))
    a = v1 + (0,) * (max_len - len(v1))
    b = v2 + (0,) * (max_len - len(v2))
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def _is_x86_marker(text: str) -> bool:
    return bool(_X86_RE.search(text.lower()))


def _is_x64_marker(text: str) -> bool:
    return bool(_X64_RE.search(text.lower()))


def _score_asset_for_arch(asset_name: str, release_label: str, target_arch: str) -> float | None:
    """Score an .exe asset for compatibility with target_arch, or None if incompatible."""
    lower = asset_name.lower()
    if not lower.endswith(".exe"):
        return None

    has_x86 = _is_x86_marker(lower)
    has_x64 = _is_x64_marker(lower)
    rel_is_x86 = _is_x86_marker(release_label)

    if target_arch == "x86":
        if has_x64:
            return None
        if has_x86:
            score = 2.0
        elif rel_is_x86:
            score = 1.0
        else:
            return None
    else:
        if has_x86:
            return None
        if rel_is_x86 and not has_x64:
            return None
        score = 2.0 if has_x64 else 1.0

    if "setup" in lower or "voicez" in lower:
        score += 0.5
    return score


def select_compatible_update(
    releases: list[dict],
    current_version: str = APP_VERSION,
    target_arch: str | None = None,
) -> UpdateInfo | None:
    """Pick the newest stable GitHub release and asset matching target_arch."""
    current_ver = parse_version(current_version)
    if current_ver is None:
        return None
    arch = target_arch or get_app_architecture()

    best_key: tuple[tuple[int, ...], float] | None = None
    best_info: UpdateInfo | None = None

    for release in releases:
        if release.get("draft") or release.get("prerelease"):
            continue

        tag_name = release.get("tag_name") or ""
        release_name = release.get("name") or ""
        ver = parse_version(tag_name) or parse_version(release_name)
        if ver is None or compare_versions(ver, current_ver) <= 0:
            continue

        release_label = f"{tag_name} {release_name}"
        assets = release.get("assets") or []

        best_asset = None
        best_asset_score = -1.0
        for asset in assets:
            name = asset.get("name") or ""
            url = asset.get("browser_download_url") or ""
            if not url:
                continue
            score = _score_asset_for_arch(name, release_label, arch)
            if score is not None and score > best_asset_score:
                best_asset_score = score
                best_asset = asset

        if best_asset is None:
            continue

        # Pad version for uniform tuple comparison across different segment counts
        padded_ver = ver + (0,) * max(0, 4 - len(ver))
        candidate_key = (padded_ver, best_asset_score)
        if best_key is None or candidate_key > best_key:
            best_key = candidate_key
            digest = best_asset.get("digest") or ""
            sha256 = digest.split(":", 1)[1].strip() if digest.startswith("sha256:") else None
            best_info = UpdateInfo(
                version=".".join(str(p) for p in ver),
                tag_name=tag_name,
                release_name=release_name or tag_name,
                arch=arch,
                asset_name=best_asset.get("name") or f"VoicezNova_{arch}.exe",
                download_url=best_asset["browser_download_url"],
                size=int(best_asset.get("size") or 0),
                sha256=sha256,
                release_notes=(release.get("body") or "").strip(),
                html_url=release.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases",
            )

    return best_info


def fetch_latest_update(
    current_version: str = APP_VERSION,
    target_arch: str | None = None,
    timeout: int = 10,
) -> UpdateInfo | None:
    """Query GitHub Releases API and return the newest compatible UpdateInfo, if any."""
    req = urllib.request.Request(
        GITHUB_RELEASES_API,
        headers={
            "User-Agent": "VoicezNova-Updater/1.0",
            "Accept": "application/vnd.github+json",
        },
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            payload = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code == 403:
            raise RuntimeError(
                "GitHub limitó temporalmente las comprobaciones de actualización. Inténtalo más tarde."
            ) from exc
        raise RuntimeError(f"GitHub respondió con el código {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"No se pudo conectar con GitHub: {exc.reason}") from exc
    releases = json.loads(payload)
    if not isinstance(releases, list):
        return None
    return select_compatible_update(releases, current_version=current_version, target_arch=target_arch)


def download_update(
    update_info: UpdateInfo,
    dest_dir: str,
    progress_cb=None,
    cancel_event: threading.Event | None = None,
) -> str:
    """Download the installer asset with progress reporting and optional SHA-256 verification."""
    os.makedirs(dest_dir, exist_ok=True)
    safe_name = os.path.basename(update_info.asset_name) or "VoicezNova_Update.exe"
    final_path = os.path.join(dest_dir, safe_name)
    part_path = final_path + ".part"

    req = urllib.request.Request(
        update_info.download_url,
        headers={"User-Agent": "VoicezNova-Updater/1.0"},
    )
    ctx = ssl.create_default_context()
    hasher = hashlib.sha256()
    downloaded = 0
    start_time = time.monotonic()
    last_report = 0.0

    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp, open(part_path, "wb") as out:
            header_len = resp.headers.get("Content-Length")
            total = int(header_len) if header_len and header_len.isdigit() else update_info.size
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise UpdateCancelledError("Descarga cancelada por el usuario.")
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)

                now = time.monotonic()
                if progress_cb and (now - last_report >= 0.05 or (total and downloaded >= total)):
                    elapsed = max(now - start_time, 0.001)
                    progress_cb(downloaded, total, downloaded / elapsed)
                    last_report = now

        if total and downloaded < total:
            raise RuntimeError("La descarga se interrumpió antes de completarse. Vuelve a intentarlo.")

        if update_info.sha256:
            actual = hasher.hexdigest().lower()
            if actual != update_info.sha256.lower():
                raise RuntimeError("Error de integridad: el archivo descargado no coincide con el SHA-256 esperado.")

        with open(part_path, "rb") as check:
            if check.read(2) != b"MZ":
                raise RuntimeError(
                    "El archivo descargado no es un ejecutable de Windows válido. "
                    "Comprueba que el release de GitHub adjunte el instalador correcto."
                )

        if os.path.exists(final_path):
            os.remove(final_path)
        os.replace(part_path, final_path)
        return final_path
    except Exception:
        if os.path.exists(part_path):
            try:
                os.remove(part_path)
            except OSError:
                pass
        raise


def is_inno_setup_installer(exe_path: str) -> bool:
    """Detect whether an executable is an Inno Setup installer."""
    try:
        with open(exe_path, "rb") as f:
            header = f.read(2 * 1024 * 1024)
        return b"Inno Setup" in header
    except OSError:
        return False


def is_admin() -> bool:
    """Return True if the current Windows process has administrator privileges."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _ps_quote(value: str) -> str:
    """Escape a string for single-quoted PowerShell literals."""
    return "'" + value.replace("'", "''") + "'"


class _SHELLEXECUTEINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("fMask", wintypes.ULONG),
        ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR),
        ("lpFile", wintypes.LPCWSTR),
        ("lpParameters", wintypes.LPCWSTR),
        ("lpDirectory", wintypes.LPCWSTR),
        ("nShow", ctypes.c_int),
        ("hInstApp", wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", wintypes.LPCWSTR),
        ("hkeyClass", wintypes.HKEY),
        ("dwHotKey", wintypes.DWORD),
        ("hIconOrMonitor", wintypes.HANDLE),
        ("hProcess", wintypes.HANDLE),
    ]


def _run_elevated_powershell(script_path: str) -> int:
    """Run a PowerShell script elevated (or directly if already admin) and return its exit code."""
    args = f'-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{script_path}"'
    if is_admin():
        proc = subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", script_path],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
        )
        return proc.wait()

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(_SHELLEXECUTEINFOW)]
    shell32.ShellExecuteExW.restype = wintypes.BOOL
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    sei = _SHELLEXECUTEINFOW()
    sei.cbSize = ctypes.sizeof(_SHELLEXECUTEINFOW)
    sei.fMask = 0x00000040 | 0x00000100  # SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC
    sei.hwnd = None
    sei.lpVerb = "runas"
    sei.lpFile = "powershell.exe"
    sei.lpParameters = args
    sei.lpDirectory = os.path.dirname(script_path)
    sei.nShow = 0  # SW_HIDE

    if not shell32.ShellExecuteExW(ctypes.byref(sei)):
        err = ctypes.get_last_error()
        if err == 1223:  # ERROR_CANCELLED
            raise UpdateCancelledError("Se canceló la solicitud de permisos de administrador.")
        raise ctypes.WinError(err)

    h_proc = sei.hProcess
    if not h_proc:
        return 0
    try:
        while True:
            wait_res = kernel32.WaitForSingleObject(h_proc, 150)
            if wait_res == 0:  # WAIT_OBJECT_0
                break
            if wait_res == 0xFFFFFFFF:  # WAIT_FAILED
                raise ctypes.WinError(ctypes.get_last_error())
        exit_code = wintypes.DWORD(0)
        if not kernel32.GetExitCodeProcess(h_proc, ctypes.byref(exit_code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(exit_code.value)
    finally:
        kernel32.CloseHandle(h_proc)


def _build_apply_script(
    downloaded_exe: str,
    current_exe: str,
    install_dir: str,
    app_pid: int,
    is_inno: bool,
) -> str:
    """Create the PowerShell helper script that safely swaps the running binary and installs."""
    q_installer = _ps_quote(downloaded_exe)
    q_current = _ps_quote(current_exe)
    q_dir = _ps_quote(install_dir)

    if is_inno:
        install_block = """
    $argString = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /NOCLOSEAPPLICATIONS'
    if ($installDir -ne '') {
        $argString = $argString + ' /DIR="' + $installDir + '"'
    }
    $argString = $argString + ' /LOG="' + $installerLog + '"'
    Write-UpdateLog "Ejecutando instalador: $installerPath"
    $proc = Start-Process -FilePath $installerPath -ArgumentList $argString -Wait -PassThru
    $exitCode = $proc.ExitCode
    Write-UpdateLog "El instalador finalizo con codigo $exitCode."
    if ($exitCode -ne 0 -and $exitCode -ne 3010) {
        throw "El instalador finalizo con error (codigo $exitCode)."
    }
"""
    else:
        install_block = """
    if ($currentExe -eq '') {
        throw 'No se puede reemplazar un ejecutable independiente cuando se ejecuta desde codigo fuente.'
    }
    Write-UpdateLog "Reemplazando ejecutable: $currentExe"
    Copy-Item -LiteralPath $installerPath -Destination $currentExe -Force
    Write-UpdateLog 'Ejecutable reemplazado.'
"""

    return f"""$ErrorActionPreference = 'Stop'
$installerPath = {q_installer}
$currentExe = {q_current}
$installDir = {q_dir}
$appPid = {int(app_pid)}
$workDir = Split-Path -Parent $installerPath
$scriptLog = Join-Path $workDir 'apply_update.log'
$installerLog = Join-Path $workDir 'installer.log'
$oldExe = ''
$renamed = $false

function Write-UpdateLog([string]$message) {{
    try {{
        Add-Content -LiteralPath $scriptLog -Value ("[{{0}}] {{1}}" -f (Get-Date).ToString('yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8
    }} catch {{ }}
}}

try {{
    Write-UpdateLog 'Iniciando actualizacion...'
    if ($currentExe -ne '' -and (Test-Path -LiteralPath $currentExe)) {{
        $oldExe = "$currentExe.old"
        if (Test-Path -LiteralPath $oldExe) {{
            Remove-Item -LiteralPath $oldExe -Force -ErrorAction SilentlyContinue
        }}
        Move-Item -LiteralPath $currentExe -Destination $oldExe -Force
        $renamed = $true
        Write-UpdateLog "Ejecutable anterior apartado: $oldExe"
    }}
{install_block}
    if ($currentExe -ne '' -and -not (Test-Path -LiteralPath $currentExe)) {{
        throw 'El instalador termino pero no se encontro el nuevo ejecutable.'
    }}

    if ($renamed -and (Test-Path -LiteralPath $oldExe)) {{
        $escapedOld = $oldExe.Replace("'", "''")
        $cleanupCmd = "Wait-Process -Id $appPid -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 500; for (`$i=0; `$i -lt 20; `$i++) {{ Remove-Item -LiteralPath '$escapedOld' -Force -ErrorAction SilentlyContinue; if (-not (Test-Path -LiteralPath '$escapedOld')) {{ break }}; Start-Sleep -Seconds 1 }}"
        Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile', '-WindowStyle', 'Hidden', '-Command', $cleanupCmd) -WindowStyle Hidden
    }}
    Write-UpdateLog 'Actualizacion completada correctamente.'
    exit 0
}} catch {{
    Write-UpdateLog ("ERROR: " + ($_ | Out-String))
    if ($renamed -and (Test-Path -LiteralPath $oldExe)) {{
        if (Test-Path -LiteralPath $currentExe) {{
            Remove-Item -LiteralPath $currentExe -Force -ErrorAction SilentlyContinue
        }}
        Move-Item -LiteralPath $oldExe -Destination $currentExe -Force -ErrorAction SilentlyContinue
    }}
    exit 1
}}
"""


def _read_log_tail(path: str, max_chars: int = 1200) -> str:
    """Return the last part of a UTF-8 log file, or an empty string."""
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            text = f.read()
    except OSError:
        return ""
    text = text.strip()
    if len(text) > max_chars:
        text = "..." + text[-max_chars:].lstrip()
    return text


def install_update(downloaded_exe: str, status_cb=None) -> None:
    """Run silent installation while keeping the current UI open until user restarts."""
    global UPDATE_APPLIED
    is_frozen = bool(getattr(sys, "frozen", False))
    current_exe = os.path.abspath(sys.executable) if is_frozen else ""
    install_dir = os.path.dirname(current_exe) if current_exe else ""
    inno = is_inno_setup_installer(downloaded_exe)

    if not inno and not is_frozen:
        raise RuntimeError(
            "El archivo descargado no es un instalador de Inno Setup y la aplicación se ejecuta desde Python."
        )

    work_dir = os.path.dirname(downloaded_exe)
    script_path = os.path.join(work_dir, "apply_update.ps1")
    script_log = os.path.join(work_dir, "apply_update.log")
    installer_log = os.path.join(work_dir, "installer.log")
    for log_path in (script_log, installer_log):
        try:
            os.remove(log_path)
        except OSError:
            pass

    script_content = _build_apply_script(
        downloaded_exe=downloaded_exe,
        current_exe=current_exe,
        install_dir=install_dir,
        app_pid=os.getpid(),
        is_inno=inno,
    )
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script_content)

    if status_cb:
        status_cb("Instalando actualización (puede solicitar permiso de administrador)...")

    exit_code = _run_elevated_powershell(script_path)
    if exit_code != 0:
        details = _read_log_tail(script_log, max_chars=400)
        installer_details = _read_log_tail(installer_log, max_chars=400)
        message = f"El instalador finalizó con error (código {exit_code})."
        if details:
            message += f"\n\nDetalles:\n{details}"
        if installer_details:
            message += f"\n\nRegistro del instalador:\n{installer_details}"
        raise RuntimeError(message)

    if current_exe and not os.path.exists(current_exe):
        raise RuntimeError(
            "La instalación terminó pero no se encontró el nuevo ejecutable. Vuelve a intentarlo."
        )

    UPDATE_APPLIED = True


def cleanup_old_update_files() -> None:
    """Clean up leftover .old binary or temporary update folder from previous updates."""
    if getattr(sys, "frozen", False):
        old_exe = os.path.abspath(sys.executable) + ".old"
        if os.path.exists(old_exe):
            try:
                os.remove(old_exe)
            except OSError:
                pass

    temp_update_dir = os.path.join(tempfile.gettempdir(), "VoicezNova_Update")
    if os.path.isdir(temp_update_dir):
        try:
            shutil.rmtree(temp_update_dir, ignore_errors=True)
        except OSError:
            pass


def _format_size(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "Desconocido"
    mb = num_bytes / (1024 * 1024)
    return f"{mb:.1f} MB"


class UpdateAvailableDialog:
    """Modal notification asking the user to update now or skip for now."""

    def __init__(self, parent: tk.Tk, update_info: UpdateInfo, on_accept, on_skip=None):
        self.parent = parent
        self.update_info = update_info
        self.on_accept = on_accept
        self.on_skip = on_skip

        self.win = tk.Toplevel(parent)
        self.win.title("Actualización disponible - Voicez Nova")
        self.win.geometry("520x520")
        self.win.configure(bg=theme.SURFACE)
        self.win.resizable(False, False)
        self.win.transient(parent)
        self.win.grab_set()
        self.win.protocol("WM_DELETE_WINDOW", self._skip)

        theme.configure_styles(self.win)
        self._center_on_parent(520, 520)
        self._build_ui()

    def _center_on_parent(self, width: int, height: int) -> None:
        self.parent.update_idletasks()
        px = self.parent.winfo_x()
        py = self.parent.winfo_y()
        pw = self.parent.winfo_width() or 1000
        ph = self.parent.winfo_height() or 740
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        outer = tk.Frame(self.win, bg=theme.SURFACE)
        outer.pack(fill=tk.BOTH, expand=True, padx=22, pady=18)

        head = tk.Frame(outer, bg=theme.SURFACE)
        head.pack(fill=tk.X)

        badge = tk.Frame(head, bg=theme.SUCCESS_BG, width=40, height=40)
        badge.pack(side=tk.LEFT)
        badge.pack_propagate(False)
        tk.Label(badge, text="\u2193", bg=theme.SUCCESS_BG, fg="#ffffff",
                 font=theme.font(16, "bold")).pack(expand=True)

        texts = tk.Frame(head, bg=theme.SURFACE)
        texts.pack(side=tk.LEFT, padx=(11, 0))
        tk.Label(texts, text="Nueva versión disponible", bg=theme.SURFACE,
                 fg=theme.TEXT, font=theme.font(13, "bold"), anchor=tk.W).pack(fill=tk.X)
        tk.Label(texts, text="Actualización compatible con este equipo", bg=theme.SURFACE,
                 fg=theme.TEXT_MUTED, font=theme.font(8), anchor=tk.W).pack(fill=tk.X)

        tk.Label(head, text=f"v{self.update_info.version}", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(10, "bold"), padx=10, pady=4).pack(side=tk.RIGHT)

        tk.Frame(outer, bg=theme.BORDER, height=1).pack(fill=tk.X, pady=(14, 14))

        info_box = tk.Frame(outer, bg=theme.CARD, highlightthickness=1,
                            highlightbackground=theme.BORDER)
        info_box.pack(fill=tk.X)
        info_inner = tk.Frame(info_box, bg=theme.CARD)
        info_inner.pack(fill=tk.X, padx=14, pady=10)

        rows = [
            ("Versión actual", f"v{APP_VERSION}", theme.TEXT),
            ("Nueva versión", f"v{self.update_info.version}", theme.SUCCESS),
            ("Arquitectura", get_arch_display_name(self.update_info.arch), theme.ACCENT),
            ("Tamaño", _format_size(self.update_info.size), theme.TEXT),
        ]
        for label, value, color in rows:
            row = tk.Frame(info_inner, bg=theme.CARD)
            row.pack(fill=tk.X, pady=1)
            tk.Label(row, text=label, width=15, anchor=tk.W,
                     font=theme.font(9), bg=theme.CARD,
                     fg=theme.TEXT_MUTED).pack(side=tk.LEFT)
            tk.Label(row, text=value, anchor=tk.W,
                     font=theme.font(9, "bold"), bg=theme.CARD,
                     fg=color).pack(side=tk.LEFT)

        tk.Label(outer, text="Novedades", font=theme.font(9, "bold"),
                 bg=theme.SURFACE, fg=theme.TEXT, anchor=tk.W).pack(fill=tk.X, pady=(14, 5))

        notes_wrap, notes = theme.text_area(outer, height=7, mono=False)
        notes_wrap.pack(fill=tk.BOTH, expand=True)
        notes.insert("1.0", self.update_info.release_notes or "Mejoras generales y correcciones.")
        notes.config(state=tk.DISABLED)

        btn_row = tk.Frame(outer, bg=theme.SURFACE)
        btn_row.pack(fill=tk.X, pady=(14, 0))

        theme.button(btn_row, "Omitir por ahora", self._skip,
                     kind="ghost").pack(side=tk.RIGHT, padx=(8, 0))
        theme.button(btn_row, "Aceptar y actualizar", self._accept,
                     kind="success").pack(side=tk.RIGHT)

    def _accept(self) -> None:
        self.win.destroy()
        self.on_accept(self.update_info)

    def _skip(self) -> None:
        self.win.destroy()
        if self.on_skip:
            self.on_skip()


class UpdateProgressWindow:
    """Modal window showing download and installation progress bars until completion."""

    def __init__(self, parent: tk.Tk, update_info: UpdateInfo, on_closed=None):
        self.parent = parent
        self.update_info = update_info
        self.on_closed = on_closed
        self.cancel_event = threading.Event()
        self.in_progress = True
        self.installing = False

        self.win = tk.Toplevel(parent)
        self.win.title("Actualizando Voicez Nova")
        self.win.geometry("520x400")
        self.win.configure(bg=theme.SURFACE)
        self.win.resizable(False, False)
        self.win.transient(parent)
        self.win.grab_set()
        self.win.protocol("WM_DELETE_WINDOW", self._on_window_close)

        theme.configure_styles(self.win)
        self._center_on_parent(520, 400)
        self._build_ui()
        self.win.lift()
        self._start_update()

    def _center_on_parent(self, width: int, height: int) -> None:
        self.parent.update_idletasks()
        px = self.parent.winfo_x()
        py = self.parent.winfo_y()
        pw = self.parent.winfo_width() or 1000
        ph = self.parent.winfo_height() or 740
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        outer = tk.Frame(self.win, bg=theme.SURFACE)
        outer.pack(fill=tk.BOTH, expand=True, padx=22, pady=18)

        head = tk.Frame(outer, bg=theme.SURFACE)
        head.pack(fill=tk.X)

        badge = tk.Frame(head, bg=theme.ACCENT, width=40, height=40)
        badge.pack(side=tk.LEFT)
        badge.pack_propagate(False)
        tk.Label(badge, text="\u21bb", bg=theme.ACCENT, fg="#ffffff",
                 font=theme.font(16, "bold")).pack(expand=True)

        texts = tk.Frame(head, bg=theme.SURFACE)
        texts.pack(side=tk.LEFT, padx=(11, 0))
        tk.Label(texts, text=f"Actualizando a v{self.update_info.version}",
                 bg=theme.SURFACE, fg=theme.TEXT, font=theme.font(13, "bold"),
                 anchor=tk.W).pack(fill=tk.X)
        self.lbl_subtitle = tk.Label(
            texts,
            text="No cierres la aplicación. Espera a que finalice la actualización.",
            font=theme.font(8),
            bg=theme.SURFACE,
            fg=theme.TEXT_MUTED,
            anchor=tk.W,
        )
        self.lbl_subtitle.pack(fill=tk.X)

        tk.Label(head, text=get_arch_display_name(self.update_info.arch),
                 bg=theme.ELEVATED, fg=theme.TEXT_MUTED, font=theme.font(8),
                 padx=9, pady=3).pack(side=tk.RIGHT)

        tk.Frame(outer, bg=theme.BORDER, height=1).pack(fill=tk.X, pady=(12, 12))

        progress_card = tk.Frame(outer, bg=theme.CARD, highlightthickness=1,
                                 highlightbackground=theme.BORDER)
        progress_card.pack(fill=tk.X)
        inner = tk.Frame(progress_card, bg=theme.CARD)
        inner.pack(fill=tk.X, padx=14, pady=12)

        dl_header = tk.Frame(inner, bg=theme.CARD)
        dl_header.pack(fill=tk.X)
        tk.Label(dl_header, text="1. Descarga", font=theme.font(9, "bold"),
                 bg=theme.CARD, fg=theme.TEXT).pack(side=tk.LEFT)
        self.lbl_dl_detail = tk.Label(dl_header, text="Iniciando...",
                                      font=theme.font(9), bg=theme.CARD,
                                      fg=theme.TEXT_MUTED)
        self.lbl_dl_detail.pack(side=tk.RIGHT)

        self.pb_download = ttk.Progressbar(inner, mode="determinate", maximum=100,
                                           style="Nova.Horizontal.TProgressbar")
        self.pb_download.pack(fill=tk.X, pady=(6, 12))

        inst_header = tk.Frame(inner, bg=theme.CARD)
        inst_header.pack(fill=tk.X)
        tk.Label(inst_header, text="2. Instalación", font=theme.font(9, "bold"),
                 bg=theme.CARD, fg=theme.TEXT).pack(side=tk.LEFT)
        self.lbl_inst_detail = tk.Label(inst_header, text="En espera...",
                                        font=theme.font(9), bg=theme.CARD,
                                        fg=theme.TEXT_MUTED)
        self.lbl_inst_detail.pack(side=tk.RIGHT)

        self.pb_install = ttk.Progressbar(inner, mode="determinate", maximum=100,
                                          style="Nova.Horizontal.TProgressbar")
        self.pb_install.pack(fill=tk.X, pady=(6, 0))

        self.banner_frame = tk.Frame(outer, bg=theme.ELEVATED, highlightthickness=1,
                                     highlightbackground=theme.BORDER)
        self.banner_frame.pack(fill=tk.X, pady=(12, 0))
        self.lbl_banner = tk.Label(
            self.banner_frame,
            text="Preparando descarga desde GitHub...",
            font=theme.font(9),
            bg=theme.ELEVATED,
            fg=theme.TEXT,
            wraplength=450,
            justify=tk.LEFT,
            anchor=tk.W,
            padx=12,
            pady=9,
        )
        self.lbl_banner.pack(fill=tk.X)

        self.btn_frame = tk.Frame(outer, bg=theme.SURFACE)
        self.btn_frame.pack(fill=tk.X, pady=(12, 0))

        self.btn_primary = theme.button(self.btn_frame, "Cancelar",
                                        self._cancel_download, kind="secondary")
        self.btn_primary.pack(side=tk.RIGHT)

        self.btn_secondary = theme.button(self.btn_frame, "", lambda: None,
                                          kind="secondary")

    def _start_update(self) -> None:
        self.cancel_event.clear()
        self.in_progress = True
        self.installing = False
        self.pb_download.config(mode="determinate", maximum=100, value=0)
        self.pb_install.stop()
        self.pb_install.config(mode="determinate", maximum=100, value=0)
        self.lbl_dl_detail.config(text="Conectando...", fg=theme.TEXT_MUTED)
        self.lbl_inst_detail.config(text="En espera...", fg=theme.TEXT_MUTED)
        self.banner_frame.config(bg=theme.ELEVATED)
        self.lbl_banner.config(bg=theme.ELEVATED, fg=theme.TEXT,
                               text="Descargando paquete de actualización...")
        self.btn_secondary.pack_forget()
        self.btn_primary.set_colors(theme.ELEVATED, theme.TEXT, theme.BORDER)
        self.btn_primary.config(text="Cancelar", command=self._cancel_download,
                                state=tk.NORMAL)

        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        temp_dir = os.path.join(tempfile.gettempdir(), "VoicezNova_Update")
        try:
            exe_path = download_update(
                self.update_info,
                temp_dir,
                progress_cb=self._on_download_progress,
                cancel_event=self.cancel_event,
            )
            self._ui(self._enter_install_phase)
            install_update(exe_path, status_cb=self._on_install_status)
            self._ui(self._on_success)
        except UpdateCancelledError as exc:
            self._ui(lambda msg=str(exc): self._on_error(msg, cancelled=True))
        except Exception as exc:
            self._ui(lambda msg=str(exc): self._on_error(msg, cancelled=False))

    def _ui(self, fn) -> None:
        try:
            if self.win.winfo_exists():
                self.win.after(0, fn)
        except (tk.TclError, RuntimeError):
            pass

    def _on_download_progress(self, downloaded: int, total: int, speed_bps: float) -> None:
        def update():
            if not self.win.winfo_exists():
                return
            dl_mb = downloaded / (1024 * 1024)
            speed_mb = speed_bps / (1024 * 1024)
            if total > 0:
                pct = min(100, int(downloaded * 100 / total))
                tot_mb = total / (1024 * 1024)
                self.pb_download["value"] = pct
                self.lbl_dl_detail.config(text=f"{pct}% — {dl_mb:.1f} / {tot_mb:.1f} MB ({speed_mb:.1f} MB/s)")
            else:
                self.lbl_dl_detail.config(text=f"{dl_mb:.1f} MB ({speed_mb:.1f} MB/s)")

        self._ui(update)

    def _enter_install_phase(self) -> None:
        self.installing = True
        self.pb_download["value"] = 100
        self.lbl_dl_detail.config(text="100% — Completado", fg=theme.SUCCESS)
        self.lbl_inst_detail.config(text="Instalando...", fg=theme.ACCENT)
        self.pb_install.config(mode="indeterminate")
        self.pb_install.start(12)
        self.lbl_banner.config(
            text="Instalando la nueva versión en segundo plano...\nAcepta el permiso de administrador si Windows lo solicita."
        )
        self.btn_primary.config(state=tk.DISABLED, text="Instalando...")

    def _on_install_status(self, msg: str) -> None:
        self._ui(lambda: self.lbl_banner.config(text=msg))

    def _on_success(self) -> None:
        self.in_progress = False
        self.installing = False
        self.pb_install.stop()
        self.pb_install.config(mode="determinate", maximum=100, value=100)
        self.lbl_inst_detail.config(text="100% — Completado", fg=theme.SUCCESS)

        self.lbl_subtitle.config(
            text="La actualización se instaló correctamente.",
            fg=theme.SUCCESS,
        )
        self.banner_frame.config(bg="#132a1a")
        self.lbl_banner.config(
            bg="#132a1a",
            fg="#b7f0c0",
            font=theme.font(9, "bold"),
            text=(
                f"¡Voicez Nova se actualizó a la versión v{self.update_info.version}!\n"
                "Por favor, cierra Voicez Nova y vuelve a abrirlo para usar la nueva versión."
            ),
        )

        self.btn_primary.set_colors(theme.SUCCESS_BG, "#ffffff", theme.SUCCESS_HOVER)
        self.btn_primary.config(
            state=tk.NORMAL,
            text="Cerrar Voicez Nova ahora",
            command=self._close_app,
        )
        self.btn_secondary.set_colors(theme.ELEVATED, theme.TEXT, theme.BORDER)
        self.btn_secondary.config(
            text="Cerrar aviso",
            command=self._close_window,
        )
        self.btn_secondary.pack(side=tk.RIGHT, padx=(0, 8))

    def _on_error(self, message: str, cancelled: bool = False) -> None:
        self.in_progress = False
        self.installing = False
        self.pb_install.stop()
        self.pb_install.config(mode="determinate", maximum=100, value=0)

        if len(message) > 320:
            message = message[:317].rstrip() + "…"

        label = "Cancelado" if cancelled else "Error"
        color = theme.WARNING if cancelled else theme.DANGER
        self.lbl_inst_detail.config(text=label, fg=color)
        banner_bg = "#2a2414" if cancelled else "#2a1618"
        banner_fg = "#f0d9a8" if cancelled else "#ffc9c4"
        self.banner_frame.config(bg=banner_bg)
        self.lbl_banner.config(
            bg=banner_bg,
            fg=banner_fg,
            text=message,
        )

        self.btn_primary.set_colors(theme.ELEVATED, theme.TEXT, theme.BORDER)
        self.btn_primary.config(
            state=tk.NORMAL,
            text="Cerrar",
            command=self._close_window,
        )
        self.btn_secondary.set_colors(theme.ACCENT, "#ffffff", theme.ACCENT_HOVER)
        self.btn_secondary.config(
            text="Reintentar",
            command=self._start_update,
        )
        self.btn_secondary.pack(side=tk.RIGHT, padx=(0, 8))

    def _cancel_download(self) -> None:
        if self.installing:
            return
        self.cancel_event.set()
        self.btn_primary.config(state=tk.DISABLED, text="Cancelando...")

    def _on_window_close(self) -> None:
        if self.installing:
            messagebox.showinfo(
                "Actualización en curso",
                "Espera a que termine la instalación antes de cerrar esta ventana.",
                parent=self.win,
            )
            return
        if self.in_progress:
            self._cancel_download()
            return
        self._close_window()

    def _close_window(self) -> None:
        self.win.destroy()
        if self.on_closed:
            self.on_closed()

    def _close_app(self) -> None:
        self.win.destroy()
        if self.on_closed:
            self.on_closed()
        self.parent.destroy()
