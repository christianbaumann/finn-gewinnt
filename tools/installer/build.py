"""Baut den Windows-Installer: eingebettetes Python, Abhängigkeiten aus uv.lock, Inno Setup.

Aufruf: uv run python tools/installer/build.py [--stage-only | --check-tag TAG]
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "tools" / "installer"
BUILD = ROOT / "build" / "installer"
DIST = ROOT / "dist"

# Prüfsumme von https://www.python.org/downloads/release/python-31411/
PYTHON_VERSION = "3.14.11"
PYTHON_SHA256 = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"
PYTHON_TAG = "".join(PYTHON_VERSION.split(".")[:2])
PYTHON_URL = (
    f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
)
ISCC_DEFAULT = Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe")
LICENSE_PATTERNS = ("LICEN[CS]E*", "COPYING*")


class BuildError(Exception):
    pass


def project_version(pyproject: Path = ROOT / "pyproject.toml") -> str:
    return tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]


def verify(file: Path, sha256: str) -> None:
    found = hashlib.sha256(file.read_bytes()).hexdigest()
    if found != sha256:
        raise BuildError(f"{file.name}: Prüfsumme {found} statt {sha256}")


def verify_tag(tag: str, version: str) -> None:
    """Ein Release-Tag muss zur Version passen, sonst meldet die App falsche Updates."""
    if tag != f"v{version}":
        raise BuildError(f"Tag {tag} passt nicht zur Version {version} in pyproject.toml")


def path_file_content() -> str:
    """Suchpfad des eingebetteten Python: nur das Paket, keine Umgebung des Rechners."""
    return f"python{PYTHON_TAG}.zip\n.\nLib\\site-packages\n"


def without_license(site_packages: Path) -> list[str]:
    return sorted(
        info.name
        for info in site_packages.glob("*.dist-info")
        if not any(found.is_file() for pattern in LICENSE_PATTERNS for found in info.rglob(pattern))
    )


def _run(*command: str | Path) -> None:
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def _embedded_python() -> Path:
    archive = BUILD / PYTHON_URL.rsplit("/", 1)[1]
    if not archive.exists():
        with urllib.request.urlopen(PYTHON_URL, timeout=60) as response:
            archive.write_bytes(response.read())
    verify(archive, PYTHON_SHA256)
    return archive


def _install(site_packages: Path, *what: str | Path) -> None:
    _run(
        "uv",
        "pip",
        "install",
        "--target",
        site_packages,
        "--python-platform",
        "x86_64-pc-windows-msvc",
        "--python-version",
        PYTHON_VERSION,
        "--only-binary",
        ":all:",
        *what,
    )


def stage() -> Path:
    """Der Programmordner, wie er installiert wird."""
    app = BUILD / "app"
    wheels = BUILD / "wheel"
    for folder in (app, wheels):
        shutil.rmtree(folder, ignore_errors=True)
    BUILD.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(_embedded_python()) as archive:
        archive.extractall(app)
    (app / f"python{PYTHON_TAG}._pth").write_text(path_file_content(), encoding="utf-8")

    site_packages = app / "Lib" / "site-packages"
    requirements = BUILD / "requirements.txt"
    _run(
        "uv",
        "export",
        "--locked",
        "--no-dev",
        "--no-emit-project",
        "--output-file",
        requirements,
    )
    _install(site_packages, "--require-hashes", "-r", requirements)
    _run("uv", "build", "--wheel", "--out-dir", wheels)
    _install(site_packages, "--no-deps", *wheels.glob("*.whl"))

    # Startdateien der Kommandos zeigen auf das Python des Baurechners
    for leftover in ("bin", "Scripts"):
        shutil.rmtree(site_packages / leftover, ignore_errors=True)
    (site_packages / ".lock").unlink(missing_ok=True)

    if missing := without_license(site_packages):
        raise BuildError(f"Ohne Lizenztext: {', '.join(missing)}")
    shutil.copy(ROOT / "LICENSE", app / "LICENSE")
    shutil.copy(HERE / "finn-gewinnt.ico", app)
    return app


def compile_setup(app: Path) -> None:
    iscc = os.environ.get("ISCC") or shutil.which("iscc") or ISCC_DEFAULT
    _run(
        iscc,
        f"/DAppVersion={project_version()}",
        f"/DSourceDir={app}",
        f"/DOutputDir={DIST}",
        HERE / "finn-gewinnt.iss",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage-only", action="store_true", help="ohne Inno Setup")
    parser.add_argument("--check-tag", metavar="TAG", help="nur Tag und Version vergleichen")
    args = parser.parse_args()
    if args.check_tag is not None:
        verify_tag(args.check_tag, project_version())
        return
    app = stage()
    if not args.stage_only:
        compile_setup(app)


if __name__ == "__main__":
    main()
