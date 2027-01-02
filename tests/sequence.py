"""Bildfolgen aus den aufgenommenen Würfen, wie sie die Kameras liefern würden."""

from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.vision.dart_axis import change_mask

FIXTURES = Path(__file__).parent / "fixtures"
FRAME_S = 1 / 30

Images = dict[str, np.ndarray]


def throw(number: int, label: str) -> Images:
    source = ReplaySource(FIXTURES / f"dart-{number:02}", label)
    return {f.camera: f.image for f in source.read().frames}


def blacked(images: Images, *names: str) -> Images:
    """Die genannten Kameras liefern nur schwarze Bilder."""
    return {n: np.zeros_like(i) if n in names else i for n, i in images.items()}


def calibrations(folder: str = "dart-01") -> dict:
    saved = storage.load_calibrations(FIXTURES / folder)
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


# Spaltengrenzen je Kamera, die in fixtures/edge-darts die drei Randdarts trennen
EDGE_STRIPS = {"cam2": (0, 850, 945, 1280), "cam3": (0, 300, 352, 1280)}


def edge_darts(order: tuple[int, int, int]) -> list[Images]:
    """Echte Aufnahme mit 3 Darts neben der Wertung: leer, dann je ein Dart mehr.

    `order` ordnet den Darts aus cam2 die Streifen in cam3 zu.
    """
    folder = FIXTURES / "edge-darts"
    empty, stuck = (storage.load_images(folder, label) for label in ("empty", "stuck"))
    steps = [empty]
    for number in range(3):
        images = {name: image.copy() for name, image in steps[-1].items()}
        for name, strip in (("cam2", number), ("cam3", order[number])):
            left, right = EDGE_STRIPS[name][strip : strip + 2]
            images[name][:, left:right] = stuck[name][:, left:right]
        steps.append(images)
    return steps
