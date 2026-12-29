import json
from pathlib import Path

import pytest

from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.vision.calibration import calibrate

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
