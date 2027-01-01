"""tools/time_detection.py, mit kleiner Bildauswahl und einem Lauf je Stand."""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
TOOL = ROOT / "tools" / "time_detection.py"
_spec = importlib.util.spec_from_file_location("time_detection", TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

FEW = ("--runs", "1", "--only", "dart-01", "real-tip-1")
SLOWDOWN_S = 0.5
# Liest nichts mehr und rechnet länger
CHANGE = f"""
import time

_original = recognize


def recognize(*args):
    time.sleep({SLOWDOWN_S})
    return Recognition(None, _original(*args).axes)
"""


def run(*args: object, **env: str) -> subprocess.CompletedProcess:
    command = [sys.executable, str(TOOL), *map(str, args)]
    return subprocess.run(
        command, capture_output=True, text=True, timeout=600, env={**os.environ, **env}
    )


def copy_checkout(target: Path) -> Path:
    target.mkdir()
    for name in ("pyproject.toml", "uv.lock", "README.md"):
        shutil.copy(ROOT / name, target)
    shutil.copytree(ROOT / "src", target / "src", ignore=shutil.ignore_patterns("__pycache__"))
    return target


def row(output: str, title: str) -> list[float]:
    """Median des Stands vorher, nachher und die Differenz."""
    line = next(s for s in output.splitlines() if s.startswith(title))
    return [float(x) for x in line.split("Median")[1].split()]


def test_same_stand_has_no_difference():
    done = run("--before", ROOT, "--no-browser", *FEW)

    assert done.returncode == 0, done.stdout + done.stderr
    assert "Keine Abweichung" in done.stdout
    for name in ("vorher", "nachher"):
        assert re.search(
            rf"^{name}: .*aus src/finn_gewinnt/__init__\.py, live\.js POLL_MS = \d+$",
            done.stdout,
            re.MULTILINE,
        )
    before, after, difference = row(done.stdout, "recognize je Dart")
    # Rauschen, weit unter der künstlichen Verlangsamung
    assert abs(difference) < 1000 * SLOWDOWN_S / 2
    assert str(ROOT) not in done.stdout


def test_slower_stand_that_reads_differently_is_reported(tmp_path):
    old = copy_checkout(tmp_path / "alter Stand ä")
    scene = old / "src" / "finn_gewinnt" / "vision" / "scene.py"
    scene.write_text(scene.read_text(encoding="utf-8") + CHANGE, encoding="utf-8")
    live_js = old / "src" / "finn_gewinnt" / "web" / "static" / "live.js"
    script = live_js.read_text(encoding="utf-8")
    live_js.write_text(re.sub(r"POLL_MS = \d+", "POLL_MS = 123", script), encoding="utf-8")

    done = run("--before", old, "--no-browser", *FEW)

    assert done.returncode == tool.EXIT_DIFFERENT, done.stdout + done.stderr
    assert "2 Abweichungen" in done.stdout
    assert "dart-01: vorher - -, nachher D20" in done.stdout
    assert "live.js POLL_MS = 123" in done.stdout
    assert row(done.stdout, "recognize je Dart")[2] < -1000 * SLOWDOWN_S / 2
    assert str(tmp_path) not in done.stdout


def test_without_before_only_own_stand_is_measured():
    done = run("--no-browser", *FEW)

    assert done.returncode == 0, done.stdout + done.stderr
    assert "nachher" in done.stdout
    assert "vorher" not in done.stdout
    assert "Differenz" not in done.stdout


def test_code_outside_of_the_checkout_is_rejected(tmp_path):
    report = {"package": str(ROOT / "src" / "finn_gewinnt" / "__init__.py"), "live_js": ""}

    with pytest.raises(tool.UsageError, match="nicht aus seinem Checkout"):
        tool.check_origin("vorher", tmp_path, report)


def test_foreign_live_js_is_rejected():
    report = {"package": str(ROOT / "src" / "finn_gewinnt" / "__init__.py"), "live_js": "x"}

    with pytest.raises(tool.UsageError, match="live.js"):
        tool.check_origin("vorher", ROOT, report)


def test_folder_without_checkout_is_rejected(tmp_path):
    done = run("--before", tmp_path, "--no-browser", *FEW)

    assert done.returncode == tool.EXIT_FAILED
    assert "kein Checkout" in done.stderr


def test_missing_chromium_names_the_install_command(tmp_path):
    # In einem leeren Ordner findet Playwright keinen Browser
    done = run(*FEW, PLAYWRIGHT_BROWSERS_PATH=str(tmp_path))

    assert done.returncode == tool.EXIT_NO_BROWSER, done.stdout + done.stderr
    assert "uv run playwright install chromium" in done.stderr
    assert "Traceback" not in done.stderr


def test_dart_time_starts_with_camera_image_even_if_skipped():
    """Wer beim ersten Bild mit Dart noch rechnet, bekommt dafür keine spätere Startzeit."""
    images = {"cam1": None}
    cameras = tool._Cameras(images, images)
    cameras.show_dart(0)
    switched = time.perf_counter()
    time.sleep(3 * tool.FRAME_S)

    cameras.read()

    assert -0.001 < cameras.shown_at - switched <= tool.FRAME_S


def test_browser_shows_the_hit():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        try:
            playwright.chromium.launch().close()
        except sync_api.Error:
            pytest.skip("Chromium fehlt: uv run playwright install chromium")

    done = run("--before", ROOT, "--throws", "1", *FEW)

    assert done.returncode == 0, done.stdout + done.stderr
    assert "nicht angezeigt" not in done.stdout.lower()
    before, after, _ = row(done.stdout, "Anzeige im Browser")
    assert all(1000 * 0.3 < value < 5000 for value in (before, after))
