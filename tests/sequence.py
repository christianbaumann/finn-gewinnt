"""Bildfolgen aus den aufgenommenen Würfen, wie sie die Kameras liefern würden."""

from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.vision.dart_axis import change_mask
from finn_gewinnt.vision.scene import DartsPulled, NewDart, Scene, Shot, judge

FIXTURES = Path(__file__).parent / "fixtures"
FRAME_S = 1 / 30

Images = dict[str, np.ndarray]


def throw(number: int, label: str) -> Images:
    source = ReplaySource(FIXTURES / f"dart-{number:02}", label)
    return {f.camera: f.image for f in source.read().frames}


def blacked(images: Images, *names: str) -> Images:
    """Die genannten Kameras liefern nur schwarze Bilder."""
    return {n: np.zeros_like(i) if n in names else i for n, i in images.items()}


def calibrations() -> dict:
    saved = storage.load_calibrations(FIXTURES / "dart-01")
    return {name: calibration for name, (_, calibration) in saved.items()}


def hand(images: Images) -> Images:
    """Eine Hand greift vor die Mitte der Scheibe."""
    result = {}
    for name, calibration in calibrations().items():
        x, y = calibration.project(np.array([(0.0, -40.0)]))[0].astype(int)
        image = images[name].copy()
        cv2.ellipse(image, (int(x), int(y)), (150, 110), 20, 0, 360, (90, 130, 200), -1)
        result[name] = image
    return result


def update(scene: Scene, frames: FrameSet, cameras: dict | None = None):
    """Wie die Live-Anzeige, aber jeder Shot wird sofort ausgewertet."""
    event = scene.update(frames)
    if isinstance(event, Shot):
        event = judge(event, cameras or calibrations())
        event.shot.occupancy.resolve(isinstance(event, NewDart))
    elif isinstance(event, DartsPulled) and not event.occupancy.dart:
        return None
    return event


class Clock:
    """Hängt Bildsätze mit 30 fps aneinander."""

    def __init__(self):
        self.now = 0.0

    def frames(self, images: Images, seconds: float = 0.6):
        for _ in range(round(seconds / FRAME_S)):
            self.now += FRAME_S
            yield FrameSet(tuple(Frame(n, i, self.now) for n, i in images.items()))


def bumped(images: Images, empty: Images, stuck: Images, shift_px: int = 8) -> Images:
    """Der in `stuck` steckende Dart ist in `images` um einige Pixel zur Seite gerückt."""
    result = {}
    for name, image in images.items():
        dart = change_mask(empty[name], stuck[name]).astype(bool)
        moved = image.copy()
        moved[dart] = empty[name][dart]
        target = np.roll(dart, shift_px, axis=1)
        moved[target] = np.roll(stuck[name], shift_px, axis=1)[target]
        result[name] = moved
    return result
