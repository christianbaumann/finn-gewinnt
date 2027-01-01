from pathlib import Path

import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.camera import FOCAL_PX, camera_from

FIXTURES = Path(__file__).parent / "fixtures"
CALIBRATIONS = {
    name: calibration
    for name, (_, calibration) in storage.load_calibrations(FIXTURES / "dart-01").items()
}
BOARD = np.array(
    [
        (p.x, p.y)
        for p in (
            board.polar(r, d)
            for r in np.linspace(0, board.BOARD_RADIUS, 6)
            for d in range(0, 360, 9)
        )
    ]
)


def on_plane(points):
    return np.c_[points, np.zeros(len(points))]


@pytest.mark.parametrize("name", CALIBRATIONS)
def test_board_plane_matches_the_calibration(name):
    calibration = CALIBRATIONS[name]
    camera = camera_from(calibration)

    error = np.linalg.norm(camera.project(on_plane(BOARD)) - calibration.project(BOARD), axis=1)

    assert error.max() < 0.5
    assert camera.rotation @ camera.rotation.T == pytest.approx(np.eye(3), abs=1e-9)
    assert np.linalg.det(camera.rotation) == pytest.approx(1)


@pytest.mark.parametrize("name", CALIBRATIONS)
def test_camera_is_in_front_of_the_board(name):
    x, y, z = camera_from(CALIBRATIONS[name]).position

    assert 150 < z < 400
    assert 180 < np.hypot(x, y) < 350


def looking_at_center(position, roll):
    """Scheibe nach Kamera, x nach rechts, y nach unten, z zur Scheibenmitte."""
    forward = -position / np.linalg.norm(position)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    c, s = np.cos(roll), np.sin(roll)
    return np.array([c * right + s * down, c * down - s * right, forward])


@pytest.mark.parametrize("position", [(-220, -125, 250), (217, -131, 253), (-5, 251, 248)])
def test_known_camera_is_recovered_from_its_homography(position):
    position = np.array(position, float)
    rotation = looking_at_center(position, 0.1)
    translation = -rotation @ position
    center = np.array((622.0, 345.0))
    intrinsic = np.array([[FOCAL_PX, 0, center[0]], [0, FOCAL_PX, center[1]], [0, 0, 1]])
    homography = intrinsic @ np.column_stack([rotation[:, 0], rotation[:, 1], translation])

    camera = camera_from(Calibration(homography / homography[2, 2], (1280, 720)))

    assert camera.center == pytest.approx(center)
    assert camera.position == pytest.approx(position)
    assert camera.rotation == pytest.approx(rotation)
    # Ein Punkt über der Scheibe, den die Homografie nicht kennt
    seen = rotation @ (30, -20, 120) + translation
    expected = FOCAL_PX * seen[:2] / seen[2] + center
    assert camera.project(np.array([(30, -20, 120.0)]))[0] == pytest.approx(expected)


def test_focal_length_that_cannot_fit_is_rejected():
    with pytest.raises(ValueError):
        camera_from(CALIBRATIONS["cam1"], focal=3000)
