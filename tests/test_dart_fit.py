"""Anpassung des 3D-Darts an gezeichnete Bilder der Kameras aus den Fixtures."""

import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.domain.board import BoardPoint, polar, score_at
from finn_gewinnt.vision.camera import camera_from
from finn_gewinnt.vision.dart_axis import change_mask
from finn_gewinnt.vision.dart_fit import GENERIC_SHAPE, _change_mask, fit_dart, search_dart
from finn_gewinnt.vision.placement import Placement

CALIBRATIONS = {
    name: calibration
    for name, (_, calibration) in storage.load_calibrations(
        Path(__file__).parent / "fixtures" / "dart-01"
    ).items()
}
CAMERAS = {name: camera_from(c) for name, c in CALIBRATIONS.items()}
BACKGROUND, DART = 120, 30


def hull(camera, placement, z0, z1, radius):
    angles = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    ring = np.c_[radius * np.cos(angles), radius * np.sin(angles)]
    body = np.vstack([np.c_[ring, np.full(len(ring), z)] for z in (z0, z1)])
    pixels = camera.project(placement.to_board(body)).astype(np.float32)
    return cv2.convexHull(pixels).astype(np.int32)


def draw(image, camera, placement, shape=GENERIC_SHAPE):
    """Zylinder für Spitze, Barrel und Schaft, dazu 4 rechteckige Flügel."""
    z = 0.0
    for length, diameter in (
        (shape.tip_length, shape.tip_diameter),
        (shape.barrel_length, shape.barrel_diameter),
        (shape.shaft_length, shape.shaft_diameter),
    ):
        cv2.fillConvexPoly(image, hull(camera, placement, z, z + length, diameter / 2), (DART,) * 3)
        z += length
    half, end = shape.flight_width / 2, z + shape.flight_length
    for x, y in ((half, 0), (-half, 0), (0, half), (0, -half)):
        wing = np.array(((0, 0, z), (x, y, z + 15), (x, y, end), (0, 0, end)), float)
        pixels = camera.project(placement.to_board(wing))
        cv2.fillConvexPoly(image, pixels.astype(np.int32), (DART,) * 3)


def photo(*placements, cameras=tuple(CAMERAS)):
    """Bild je Kamera, die nicht genannten sehen keinen Dart."""
    images = {}
    for name, camera in CAMERAS.items():
        images[name] = np.full((720, 1280, 3), BACKGROUND, np.uint8)
        for placement in placements if name in cameras else ():
            draw(images[name], camera, placement)
    return images


def distance(first, second):
    return math.dist((first.x, first.y), (second.x, second.y))


@pytest.mark.parametrize(
    "truth",
    (
        Placement(BoardPoint(4.0, 103.0), 20, 20, 10),
        Placement(polar(164, 126), 35, 250, 50),
        Placement(polar(40, 250), 8, 90, 0),
    ),
)
def test_free_dart_is_found_without_any_axis(truth):
    found = fit_dart(photo(), photo(truth), photo(), CALIBRATIONS, {})

    assert distance(found, truth.point) < 2
    assert score_at(found) == score_at(truth.point)


def test_dart_beside_stuck_ones_ignores_what_they_cover():
    stuck = [Placement(polar(100, 0), 20, 350, 0), Placement(polar(103, 12), 25, 20, 30)]
    truth = Placement(polar(104, 354), 18, 10, 20)

    found = fit_dart(photo(*stuck), photo(*stuck, truth), photo(), CALIBRATIONS, {})

    assert distance(found, truth.point) < 3


def test_axes_of_the_rules_give_the_start():
    truth = Placement(polar(130, 40), 25, 30, 0)
    axes = {}
    for name, camera in CAMERAS.items():
        tail, tip = camera.project(truth.to_board(np.array(((0, 0, 80.0), (0, 0, 0.0)))))
        axes[name] = (tuple(tail), tuple(tip))

    found = search_dart(photo(), photo(truth), photo(), CALIBRATIONS, axes)

    assert distance(found.placement.point, truth.point) < 2
    assert found.score > 0.7


def test_one_camera_is_not_enough():
    truth = Placement(polar(100, 0), 20, 0, 0)
    after = photo(truth, cameras=("cam1",))

    assert fit_dart(photo(), after, photo(), CALIBRATIONS, {}) is None


def test_a_change_that_no_dart_explains_gives_no_point():
    after = photo()
    for name, camera in CAMERAS.items():
        x, y = camera.project(np.array(((0.0, 0.0, 0.0),)))[0].astype(int)
        cv2.circle(after[name], (int(x), int(y)), 70, (DART,) * 3, -1)

    assert fit_dart(photo(), after, photo(), CALIBRATIONS, {}) is None


@pytest.mark.parametrize("name", sorted(CALIBRATIONS))
def test_change_mask_on_the_cut_out_equals_the_one_on_the_whole_image(name):
    folder = Path(__file__).parent / "fixtures" / "dart-01"
    before, after = (storage.load_images(folder, label)[name] for label in ("before", "after"))

    np.testing.assert_array_equal(_change_mask(before, after), change_mask(before, after))
