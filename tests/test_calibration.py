import math

import numpy as np
import pytest

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import CalibrationError, calibrate

CAMERAS = ["cam1", "cam2", "cam3"]
RADII = {
    "t": board.TRIPLE_INNER_RADIUS,
    "T": board.TRIPLE_OUTER_RADIUS,
    "d": board.DOUBLE_INNER_RADIUS,
    "D": board.DOUBLE_OUTER_RADIUS,
}
BOUNDARIES = np.array(
    [
        (p.x, p.y)
        for radius in (*RADII.values(), board.OUTER_BULL_RADIUS)
        for degrees in range(0, 360, 9)
        for p in [board.polar(radius, degrees)]
    ]
)
CLICK_ERROR_PX = 5
# Feste Fehlerrichtungen je Klick in Grad
ERROR_DIRECTIONS = [(0, 90, 180, 270), (45, 45, 45, 45), (200, 20, 200, 20), (135, 315, 225, 45)]


@pytest.mark.parametrize("name", CAMERAS)
def test_wire_crossings_deviate_at_most_2_mm(name, calibrations, truth):
    for crossing in truth[name]["crossings"]:
        expected = board.polar(RADII[crossing["ring"]], crossing["degrees"])
        actual = calibrations[name].point_to_board(crossing["pixel"])

        assert math.dist((actual.x, actual.y), (expected.x, expected.y)) <= 2, crossing


@pytest.mark.parametrize("name", CAMERAS)
@pytest.mark.parametrize("directions", ERROR_DIRECTIONS)
def test_inaccurate_clicks_give_same_boundaries(name, directions, images, calibrations, truth):
    angles = np.radians(directions)
    clicks = truth[name]["clicks"] + CLICK_ERROR_PX * np.c_[np.cos(angles), np.sin(angles)]

    refined = calibrate(images[name], clicks)

    seen = calibrations[name].project(BOUNDARIES)
    assert np.linalg.norm(refined.unproject(seen) - BOUNDARIES, axis=1).max() <= 1


@pytest.mark.parametrize(
    "change,message",
    [
        (lambda c: c[::-1], "gegen den Uhrzeigersinn"),
        (lambda c: [c[0], c[2], c[1], c[3]], "kein Viereck"),
        (lambda c: c[1:] + c[:1], "Ringfarben"),
        (lambda c: c[:3], "4 Klicks"),
        (lambda c: [(-1, 0), *c[1:]], "außerhalb"),
        (lambda c: [(10, 10), (20, 10), (20, 20), (10, 20)], "zu dicht"),
        (lambda c: [(100, 200), (900, 220), (880, 700), (120, 680)], "Drähte passen nicht"),
    ],
)
def test_unusable_clicks_are_rejected_with_reason(change, message, images, truth):
    with pytest.raises(CalibrationError, match=message):
        calibrate(images["cam1"], change(truth["cam1"]["clicks"]))
