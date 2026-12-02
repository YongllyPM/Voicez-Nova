"""Build Voicez Nova for 64-bit and 32-bit and create both installers.

Usage:
    python build.py            # builds x64 + x86 (if available) + installers
    python build.py --x64      # only 64-bit
    python build.py --x86      # only 32-bit
    python build.py --no-installer
    python build.py --clean    # ignore PyInstaller's cache (slower, needs more RAM)

The installers are written to the ``installer`` folder with names that the
automatic updater can tell apart:

    VoicezNova_Setup_v<version>_x64.exe
    VoicezNova_Setup_v<version>_x86.exe

Upload BOTH files to the same GitHub release so each PC downloads the build
that matches its architecture.

Code signing (required for Smart App Control / SmartScreen):

    Set VOICEZ_SIGN_PFX to a .pfx file (plus VOICEZ_SIGN_PFX_PASSWORD), or
    VOICEZ_SIGN_THUMBPRINT, or VOICEZ_SIGN_SUBJECT, and the build signs both
    executables and both installers with signtool. See SIGNING.md.
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import updater  # noqa: E402  (needs the repo root on sys.path)


def run(cmd: list[str]) -> None:
    print(">> " + " ".join(cmd))
    subprocess.run(cmd, check=True)


def python_for(arch: str) -> list[str] | None:
    """Return the command prefix for a 64-bit or 32-bit Python 3.12, if present."""
    launcher = shutil.which("py")
    if launcher:
        spec = "-3.12-32" if arch == "x86" else "-3.12"
        try:
            probe = subprocess.run(
                [launcher, spec, "-c", "import sys;print(sys.maxsize > 2**32)"],
                capture_output=True,
                text=True,
            )
        except OSError:
            probe = None
        if probe is not None and probe.returncode == 0:
            is_64 = probe.stdout.strip().endswith("True")
            if (arch == "x64") == is_64:
                return [launcher, spec]
    if arch == "x64" and sys.maxsize > 2**32:
        return [sys.executable]
    return None


def ensure_pyinstaller(python: list[str]) -> None:
    probe = subprocess.run(
        python + ["-m", "PyInstaller", "--version"],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        print("PyInstaller no está instalado en este Python; instalando...")
        run(python + ["-m", "pip", "install", "--upgrade", "pyinstaller"])


def check_versions() -> str:
    version = updater.APP_VERSION
    for iss in ("VoicezNova.iss", "VoicezNova_x86.iss"):
        with open(iss, encoding="utf-8") as f:
            text = f.read()
        match = re.search(r'#define\s+MyAppVersion\s+"([^"]+)"', text)
        found = match.group(1) if match else "?"
        if found != version:
            raise SystemExit(
                f"La versión de {iss} es {found} pero updater.py usa {version}.\n"
                "Iguala las versiones antes de compilar."
            )
    print(f"Versión de la aplicación: {version}")
    return version


def find_iscc() -> str | None:
    found = shutil.which("iscc")
    if found:
        return found
    patterns = [
        r"C:\Program Files\Inno Setup*\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup*\ISCC.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Programs\Inno Setup*\ISCC.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), r"Inno Setup*\ISCC.exe"),
    ]
    for pattern in patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]
    return None


def find_signtool() -> str | None:
    """Locate signtool.exe (PATH or the Windows SDK)."""
    found = shutil.which("signtool")
    if found:
        return found
    roots = [
        os.environ.get("ProgramFiles(x86)"),
        os.environ.get("ProgramFiles"),
    ]
    candidates: list[str] = []
    for root in roots:
        if not root:
            continue
        candidates.extend(
            glob.glob(os.path.join(root, "Windows Kits", "10", "bin", "*", "x64", "signtool.exe"))
        )
        candidates.extend(
            glob.glob(os.path.join(root, "Windows Kits", "10", "bin", "*", "x86", "signtool.exe"))
        )
    if not candidates:
        return None
    # Prefer the newest SDK, and the x64 tool.
    candidates.sort(key=lambda p: ("x64" in p.lower(), p), reverse=True)
    return candidates[0]


def signing_selector() -> list[str] | None:
    """Return the signtool certificate selector from the environment, if configured."""
    pfx = os.environ.get("VOICEZ_SIGN_PFX")
    if pfx:
        selector = ["/f", pfx]
        password = os.environ.get("VOICEZ_SIGN_PFX_PASSWORD")
        if password:
            selector += ["/p", password]
        return selector
    thumbprint = os.environ.get("VOICEZ_SIGN_THUMBPRINT")
    if thumbprint:
        return ["/sha1", thumbprint.replace(" ", "")]
    subject = os.environ.get("VOICEZ_SIGN_SUBJECT")
    if subject:
        return ["/n", subject]
    return None


def sign_file(path: str) -> bool:
    """Sign a binary with Authenticode. Returns False when no certificate is configured."""
    selector = signing_selector()
    if selector is None:
        return False
    signtool = find_signtool()
    if signtool is None:
        raise SystemExit(
            "Hay un certificado configurado pero no se encontró signtool.exe.\n"
            "Instala el Windows SDK (https://developer.microsoft.com/windows/downloads/windows-sdk/)\n"
            "o firma en la nube con SignPath (ver SIGNING.md)."
        )
    timestamp = os.environ.get("VOICEZ_SIGN_TIMESTAMP", "http://timestamp.digicert.com")
    print(f">> Firmando: {path}")
    result = subprocess.run(
        [signtool, "sign", "/fd", "SHA256", "/tr", timestamp, "/td", "SHA256", *selector, path]
    )
    if result.returncode != 0:
        raise SystemExit(f"signtool no pudo firmar {path}")
    verify = subprocess.run(
        [signtool, "verify", "/pa", path], capture_output=True, text=True
    )
    if verify.returncode != 0:
        print(verify.stdout.strip())
        print(verify.stderr.strip())
        raise SystemExit(f"La firma de {path} no se pudo verificar")
    print(f"OK: firma verificada ({path})")
    return True


def build_binary(arch: str, clean: bool = False) -> None:
    python = python_for(arch)
    if python is None:
        raise SystemExit(
            f"No se encontró Python 3.12 {'de 32 bits (py -3.12-32)' if arch == 'x86' else 'de 64 bits (py -3.12)'}.\n"
            "Instálalo desde https://www.python.org/downloads/windows/ y vuelve a intentarlo."
        )
    ensure_pyinstaller(python)
    dist = "dist" if arch == "x64" else "dist_x86"
    spec = "VoicezNova.spec" if arch == "x64" else "VoicezNova_x86.spec"
    cmd = python + [
        "-m",
        "PyInstaller",
        "--noconfirm",
        f"--distpath={dist}",
        f"--workpath={os.path.join('build', arch)}",
        spec,
    ]
    if clean:
        cmd.insert(3, "--clean")
    run(cmd)
    exe = os.path.join(dist, "VoicezNova.exe")
    if not os.path.exists(exe):
        raise SystemExit(f"PyInstaller no generó {exe}")
    sign_file(exe)
    print(f"OK: {exe}")


def build_installer(iscc: str, iss: str) -> None:
    run([iscc, iss])


def main() -> None:
    args = set(sys.argv[1:])
    build_x64 = "--x86" not in args
    build_x86 = "--x64" not in args
    clean = "--clean" in args

    print("=" * 46)
    print(" Voicez Nova - compilación")
    print("=" * 46)

    check_versions()

    if signing_selector() is None:
        print()
        print("AVISO: no hay certificado de firma configurado.")
        print("Los .exe quedarán SIN FIRMAR y Control Inteligente de Aplicaciones")
        print("(Smart App Control) o SmartScreen pueden bloquearlos. Ver SIGNING.md.")

    if build_x64:
        build_binary("x64", clean=clean)
    if build_x86:
        build_binary("x86", clean=clean)

    iscc = find_iscc()
    installer_paths: list[str] = []
    if "--no-installer" in args:
        print("Instaladores omitidos por --no-installer.")
    elif iscc is None:
        print()
        print("AVISO: Inno Setup (ISCC.exe) no está instalado.")
        print("Descárgalo desde https://jrsoftware.org/isdl.php y vuelve a ejecutar")
        print("este script para generar los instaladores.")
    else:
        print(f"Inno Setup: {iscc}")
        if build_x64:
            build_installer(iscc, "VoicezNova.iss")
            installer_paths.append(
                os.path.join("installer", f"VoicezNova_Setup_v{updater.APP_VERSION}_x64.exe")
            )
        if build_x86:
            build_installer(iscc, "VoicezNova_x86.iss")
            installer_paths.append(
                os.path.join("installer", f"VoicezNova_Setup_v{updater.APP_VERSION}_x86.exe")
            )

    print()
    print("=" * 46)
    print(" Compilación terminada")
    print("=" * 46)
    existing = [p for p in installer_paths if os.path.exists(p)]
    for path in existing:
        sign_file(path)
    if existing:
        print("Sube estos instaladores al mismo release de GitHub:")
        for path in existing:
            size = os.path.getsize(path) / (1024 * 1024)
            print(f"  - {path} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
