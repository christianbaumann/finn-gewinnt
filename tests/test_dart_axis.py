import cv2
import numpy as np
import pytest
from sequence import calibrations as recorded_calibrations
from sequence import throw

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.dart_axis import find_dart_axis
from finn_gewinnt.vision.locate import Confidence, locate


def detect(before, after, calibrations):
    axes = {n: find_dart_axis(before[n], after[n], c) for n, c in calibrations.items()}
    return locate([calibrations[n].to_board(a) for n, a in axes.items() if a])


def test_dart_with_tip_at_image_edge_is_scored(images, only_d15, calibrations):
    hit = detect(images, only_d15, calibrations)

    assert score_at(hit.point).label == "D15"
    assert (hit.cameras, hit.confidence) == (3, Confidence.SURE)


def test_darts_already_in_board_do_not_change_result(without_d15, darts, calibrations):
    hit = detect(without_d15, darts, calibrations)

    assert score_at(hit.point).label == "D15"


@pytest.mark.parametrize(
    "factor", [1.0, 0.75, 1.35, 0.5], ids=["unverändert", "Schatten", "heller", "dunkler"]
)
def test_no_axis_without_new_object(factor, images, calibrations):
    after = np.clip(images["cam1"] * factor, 0, 255).astype(np.uint8)

    assert find_dart_axis(images["cam1"], after, calibrations["cam1"]) is None


def test_movement_beside_dart_axis_does_not_pull_tip_off_the_board():
    """Etwa eine Person im Hintergrund, deren Umriss fast die Dartachse verlängert."""
    before, after = (throw(4, label)["cam1"] for label in ("before", "after"))
    calibration = recorded_calibrations()["cam1"]
    _, tip = find_dart_axis(before, after, calibration)

    moved = cv2.line(after.copy(), (652, 155), (666, 55), (255, 0, 255), 7)

    assert find_dart_axis(before, moved, calibration)[1] == pytest.approx(tip, abs=10)


def test_dart_in_number_ring_is_found():
    """Der Dart steckt neben der Wertung und ragt im Bild von der Scheibe weg."""
    before = throw(1, "before")["cam1"]
    calibration = recorded_calibrations()["cam1"]
    point = board.polar(205, 180)
    x, y = calibration.project(np.array([(point.x, point.y)]))[0].round().astype(int)
    after = cv2.line(before.copy(), (int(x), int(y)), (int(x) + 10, int(y) - 100), (255, 0, 255), 8)

    _, tip = find_dart_axis(before, after, calibration)

    assert tip == pytest.approx((x, y), abs=10)
