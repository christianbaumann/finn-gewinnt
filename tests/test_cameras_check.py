"""Zuordnung der Kameras und Erkennen verrutschter Kameras an den aufgenommenen Würfen."""

from itertools import permutations

import cv2
import numpy as np
import pytest
from sequence import Clock, calibrations, hand, throw, update

from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.calibration import align, match_cameras
from finn_gewinnt.vision.scene import ADOPT_S, DartsPulled, NewDart, Scene

NAMES = ["cam1", "cam2", "cam3"]


@pytest.fixture(scope="module")
def reference():
    return throw(1, "before")


def shifted(image, dx, dy=0):
    return cv2.warpAffine(image, np.float32([[1, 0, dx], [0, 1, dy]]), image.shape[1::-1])


def dimmed(images):
    return {name: cv2.convertScaleAbs(image, alpha=0.5) for name, image in images.items()}


@pytest.mark.parametrize("order", list(permutations(NAMES)))
def test_swapped_cameras_are_assigned(order, reference):
    images = throw(2, "before")
    current = {key: images[name] for key, name in zip(NAMES, order, strict=True)}

    assignment = match_cameras(reference, calibrations(), current)

    assert assignment == {name: key for key, name in zip(NAMES, order, strict=True)}


@pytest.mark.parametrize(
    "change",
    [
        lambda images: {n: np.zeros_like(i) for n, i in images.items()},
        lambda images: {n: images["cam1"] for n in images},
        lambda images: {**images, "cam2": shifted(images["cam2"], 200)},
    ],
)
def test_unsuitable_images_are_not_assigned(change, reference):
    assert match_cameras(reference, calibrations(), change(reference)) is None


@pytest.mark.parametrize("offset", [(10, 0), (0, 10), (-7, 7), (60, 0)])
def test_shifted_image_counts_as_moved(offset, reference):
    calibration = calibrations()["cam2"]

    result = align(reference["cam2"], shifted(reference["cam2"], *offset), calibration)

    assert result.moved


@pytest.mark.parametrize(
    "images",
    [
        lambda: throw(3, "after"),
        lambda: throw(9, "after"),
        lambda: throw(13, "after"),
        lambda: hand(throw(3, "after")),
        lambda: dimmed(throw(3, "after")),
    ],
    ids=["darts", "enge Darts", "anderes Licht", "Hand", "dunkel"],
)
def test_darts_hand_and_light_are_no_movement(images, reference):
    current = images()

    for name, calibration in calibrations().items():
        assert not align(reference[name], current[name], calibration).moved, name


def test_moved_camera_is_reported_and_not_evaluated(reference):
    scene, clock = Scene(calibrations(), reference), Clock()

    def show(images):
        return [e for f in clock.frames(images) if (e := update(scene, f))]

    def bumped(images):
        return {**images, "cam2": shifted(images["cam2"], 10)}

    assert not show(throw(2, "before")) and not scene.moved
    assert not show(bumped(throw(2, "before")))
    assert scene.moved == {"cam2"}

    (event,) = show(bumped(throw(2, "after")))

    assert isinstance(event, NewDart)
    assert set(event.axes) == {"cam1", "cam3"}
    assert score_at(event.hit.point).label == "D6"


def covered(images):
    """Etwas verdeckt fast die ganze Scheibe."""
    result = {}
    for name, calibration in calibrations().items():
        x, y = calibration.project(np.array([(0.0, 0.0)]))[0].astype(int)
        image = images[name].copy()
        cv2.ellipse(image, (int(x), int(y)), (400, 300), 0, 0, 360, (90, 130, 200), -1)
        result[name] = image
    return result


def dark(images):
    """Fast schwarz: lauter Nullen gälten als Kameraausfall."""
    return {name: np.full_like(image, 1) for name, image in images.items()}


class Watched:
    def __init__(self, reference):
        self.scene, self.clock = Scene(calibrations(), reference), Clock()

    def show(self, images, seconds=0.6):
        return [e for f in self.clock.frames(images, seconds) if (e := update(self.scene, f))]


@pytest.mark.parametrize(
    ("obstruction", "seconds"), [(covered, 1.0), (dark, 1.0), (dark, ADOPT_S + 3)]
)
def test_dart_stuck_during_obstruction_is_found_afterwards(obstruction, seconds, reference):
    watched = Watched(reference)
    watched.show(throw(2, "before"))

    assert not watched.show(obstruction(throw(2, "before")), seconds)
    (event,) = watched.show(throw(2, "after"))

    assert isinstance(event, NewDart) and score_at(event.hit.point).label == "D6"
    assert not watched.scene.moved
    assert [type(e) for e in watched.show(throw(2, "before"))] == [DartsPulled]


def test_obstruction_counts_as_movement_only_when_it_stays(reference):
    watched = Watched(reference)
    watched.show(throw(2, "before"))

    watched.show(covered(throw(2, "before")), ADOPT_S - 1)
    assert not watched.scene.moved

    watched.show(covered(throw(2, "before")), 3)
    assert watched.scene.moved == set(NAMES)
