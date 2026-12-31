from pathlib import Path

import cv2
import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.steel_tip import find_steel_tip

FIXTURES = Path(__file__).parent / "fixtures"
# Abgelesene Spitzen sind höchstens so genau
TOLERANCE_PX = 4
# Achsen fest vorgegeben, damit die Tests nicht an der Achssuche hängen
CLEAR_STEEL = ("real-tip-3", "cam2", ((567.6, 250.4), (544.5, 305.8)))
ON_BLACK_HAND_AXIS = ("real-beside-stuck-3", "cam2", ((737.0, 390.0), (731.0, 418.0)))


def case(name: str, camera: str):
    folder = FIXTURES / name
    _, (dart,) = storage.load_turn(folder)
    before, after = (
        storage.load_images(folder, label)[camera] for label in (dart.before, dart.after)
    )
    return before, after, storage.load_calibrations(folder)[camera][1]


@pytest.mark.parametrize(
    ("name", "camera", "axis", "tip"),
    [(*CLEAR_STEEL, (538.5, 317.4)), (*ON_BLACK_HAND_AXIS, (731.0, 422.0))],
    ids=["helles Feld", "schwarzes Feld"],
)
def test_visible_tip_is_found(name, camera, axis, tip):
    before, after, calibration = case(name, camera)

    found = find_steel_tip(before, after, calibration, axis)

    assert found == pytest.approx(tip, abs=TOLERANCE_PX)


@pytest.mark.parametrize(
    ("name", "camera", "axis"),
    [
        ("real-tip-1", "cam3", ((567.4, 324.0), (568.4, 384.0))),
        ("real-beside-stuck-3", "cam3", ((483.1, 186.1), (474.9, 245.6))),
    ],
    ids=["Barrel von vorn", "kurzes Stück Schaft"],
)
def test_hidden_tip_gives_nothing(name, camera, axis):
    before, after, calibration = case(name, camera)

    assert find_steel_tip(before, after, calibration, axis) is None


@pytest.mark.parametrize(
    ("degrees", "length"), [(0, 40), (35, 12)], ids=["Draht geradeaus", "abknickender Schatten"]
)
def test_thin_trace_without_clear_end_gives_nothing(degrees, length):
    """Setzt an der sichtbaren Spitze einen dünnen Strich an."""
    name, camera, axis = CLEAR_STEEL
    before, after, calibration = case(name, camera)
    tip = np.array(find_steel_tip(before, after, calibration, axis))
    direction = np.subtract(axis[1], axis[0])
    turn = cv2.getRotationMatrix2D((0, 0), degrees, 1)[:, :2]
    end = tip + length * turn @ (direction / np.linalg.norm(direction))
    drawn = cv2.line(after.copy(), tip.astype(int), end.astype(int), (255, 0, 255), 3)

    assert find_steel_tip(before, drawn, calibration, axis) is None


def test_tip_beside_the_board_gives_nothing():
    name, camera, axis = CLEAR_STEEL
    before, after, calibration = case(name, camera)
    shift = np.array([[1, 0, 500], [0, 1, 0], [0, 0, 1]])
    elsewhere = Calibration(shift @ calibration.board_to_image, calibration.size)

    assert find_steel_tip(before, after, elsewhere, axis) is None
