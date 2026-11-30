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
    if existing:
        print("Sube estos instaladores al mismo release de GitHub:")
        for path in existing:
            size = os.path.getsize(path) / (1024 * 1024)
            print(f"  - {path} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
