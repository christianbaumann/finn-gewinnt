import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.vision.calibration import calibrate
from finn_gewinnt.vision.dart_axis import DIFF_THRESHOLD, find_dart_axis

FIXTURE = Path(__file__).parent / "fixtures" / "throw-01"


@pytest.fixture(scope="session")
def truth():
    """Klicks und von Hand abgelesene Drahtkreuzungen je Kamera."""
    return json.loads((FIXTURE / "calibration.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def images():
    return {f.camera: f.image for f in ReplaySource(FIXTURE, "empty").read().frames}


@pytest.fixture(scope="session")
def calibrations(images, truth):
    return {name: calibrate(images[name], truth[name]["clicks"]) for name in images}


# Umrisse des D15-Darts je Kamera, in cam3 liegt seine Spitze am Bildrand
D15_BOXES = {
    "cam1": [(370, 180), (415, 180), (415, 300), (370, 300)],
    "cam2": [(910, 90), (1015, 90), (1015, 335), (910, 335)],
    "cam3": [(465, 420), (645, 420), (645, 720), (465, 720)],
}


def _paste(target: np.ndarray, source: np.ndarray, box: list) -> np.ndarray:
    mask = np.zeros(target.shape[:2], np.uint8)
    cv2.fillConvexPoly(mask, np.array(box), 1)
    return np.where(mask[..., None] > 0, source, target)


@pytest.fixture(scope="session")
def darts():
    return {f.camera: f.image for f in ReplaySource(FIXTURE, "darts").read().frames}


@pytest.fixture(scope="session")
def only_d15(images, darts):
    """Leere Scheibe, auf der nur der D15-Dart steckt."""
    return {name: _paste(images[name], darts[name], D15_BOXES[name]) for name in images}


@pytest.fixture(scope="session")
def without_d15(images, darts):
    """Die beiden Bull-Darts stecken schon."""
    return {name: _paste(darts[name], images[name], D15_BOXES[name]) for name in images}


@pytest.fixture
def faint_third_camera(monkeypatch):
    """Die dritte Kamera sieht den Dart erst beim zweiten, empfindlicheren Versuch."""
    calls = []

    def find(*args):
        if args[-1] == DIFF_THRESHOLD:
            calls.append(args)
            if len(calls) % 3 == 0:
                return None
        return find_dart_axis(*args)

    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", find)


@pytest.fixture
def page():
    """Browserseite für die Browsertests, Helfer dazu in browser.py."""
    from browser import open_page  # ohne Playwright werden nur diese Tests übersprungen

    with open_page() as page:
        yield page
