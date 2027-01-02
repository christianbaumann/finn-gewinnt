import math

import cv2
import numpy as np
import pytest
from sequence import calibrations as recorded_calibrations

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration, CalibrationError, calibrate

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


def test_black_image_of_a_lost_camera_cannot_be_calibrated(images, truth):
    # Beim Neukalibrieren aus "live" liefert eine ausgefallene Kamera Schwarzbilder
    with pytest.raises(CalibrationError):
        calibrate(np.zeros_like(images["cam1"]), truth["cam1"]["clicks"])


IMAGE_SIZE = (1280, 720)
# Brennweite in px, Kameraposition in mm vor der Scheibe (x, y, Abstand)
POSES = [
    (700, (0, -350, 300)),
    (750, (320, 180, 330)),
    (600, (-280, 250, 450)),
]
BOARD_POINTS = np.array([(0, 0), (0, 165), (103, 0), (-90, -120), (60, -40)], float)
FLIGHT_HEIGHT_MM = 80


def _synthetic_camera(focal, position):
    """Kamera an `position`, Blick auf die Scheibenmitte. z zeigt aus der Scheibe."""
    forward = -np.array(position, float) / np.linalg.norm(position)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    rotation = np.array([right, np.cross(forward, right), forward])
    matrix = np.array([[focal, 0, IMAGE_SIZE[0] / 2], [0, focal, IMAGE_SIZE[1] / 2], [0, 0, 1]])
    translation = -rotation @ position

    def project(points):
        image, _ = cv2.projectPoints(
            points, cv2.Rodrigues(rotation)[0], translation, matrix.astype(float), None
        )
        return image[:, 0]

    homography = matrix @ np.column_stack([rotation[:, :2], translation])
    return homography, project


@pytest.mark.parametrize("focal,position", POSES)
# Eine Homografie gilt nur bis auf den Faktor, auch mit anderem Vorzeichen
@pytest.mark.parametrize("scale", [1, -2])
def test_dart_direction_matches_point_above_board(focal, position, scale):
    homography, project = _synthetic_camera(focal, position)
    calibration = Calibration(scale * homography / homography[2, 2], IMAGE_SIZE)
    tips = np.c_[BOARD_POINTS, np.zeros(len(BOARD_POINTS))]

    pixels = project(tips)
    expected = project(tips + (0, 0, FLIGHT_HEIGHT_MM)) - pixels
    expected /= np.linalg.norm(expected, axis=1)[:, None]

    actual = [calibration.dart_direction(pixel) for pixel in pixels]
    np.testing.assert_allclose(actual, expected, atol=1e-6)


@pytest.mark.parametrize("focal,position", POSES)
@pytest.mark.parametrize("scale", [1, -2])
def test_camera_position_is_recovered(focal, position, scale):
    homography, _ = _synthetic_camera(focal, position)
    calibration = Calibration(scale * homography / homography[2, 2], IMAGE_SIZE)

    np.testing.assert_allclose(calibration.camera_position(), position, atol=1e-6)


def test_camera_position_keeps_distance_with_imperfect_homography():
    """Hauptpunkt neben der Bildmitte: die Achsen der Scheibe stehen nicht mehr genau senkrecht."""
    homography, _ = _synthetic_camera(700, (0, -350, 300))
    shifted = np.array([[1, 0, -60], [0, 1, 0], [0, 0, 1]]) @ homography
    calibration = Calibration(shifted, IMAGE_SIZE)
    width, height = IMAGE_SIZE
    focal = calibration._camera()[0]
    intrinsic = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]])
    pose = np.linalg.solve(intrinsic, shifted)
    distance = np.linalg.norm(pose[:, 2]) / np.linalg.norm(pose[:, :2], axis=0).mean()

    # Eine Drehung ändert den Abstand zur Scheibenmitte nicht
    np.testing.assert_allclose(np.linalg.norm(calibration.camera_position()), distance)


@pytest.mark.parametrize(
    "homography",
    [
        [[2, 0, 640], [0, -2, 360], [0, 0, 1]],
        [[2, 0, 640], [0, -1, 360], [0, 0, 1]],
    ],
    ids=["frontal", "keine Brennweite passt"],
)
def test_camera_position_is_none_without_focal_length(homography):
    assert Calibration(np.array(homography, float), IMAGE_SIZE).camera_position() is None


# Je Kamera und Wurf dart-01 bis dart-13, an den Bildern abgelesen: (Spitze, Punkt Richtung Flights)
RECORDED_DARTS = {
    "cam1": [
        ((854, 300), (893, 176)),
        ((892, 718), (975, 480)),
        ((208, 572), (70, 320)),
        ((593, 418), (620, 190)),
        ((558, 420), (560, 200)),
        ((440, 262), (456, 180)),
        ((768, 350), (810, 176)),
        ((744, 332), (752, 180)),
        ((762, 345), (785, 180)),
        ((518, 258), (518, 176)),
        ((487, 282), (481, 182)),
        ((538, 718), (555, 500)),
        ((356, 432), (262, 260)),
    ],
    "cam2": [
        ((392, 300), (360, 175)),
        ((773, 258), (782, 170)),
        ((1014, 570), (1140, 300)),
        ((646, 420), (636, 180)),
        ((668, 420), (688, 200)),
        ((400, 718), (478, 350)),
        ((480, 335), (455, 170)),
        ((465, 345), (445, 175)),
        ((487, 325), (497, 200)),
        ((370, 590), (250, 320)),
        ((506, 556), (480, 280)),
        ((926, 336), (970, 170)),
        ((820, 564), (930, 340)),
    ],
    "cam3": [
        ((608, 716), (620, 540)),
        ((288, 395), (215, 250)),
        ((620, 208), (620, 170)),
        ((627, 398), (615, 200)),
        ((636, 380), (633, 200)),
        ((976, 410), (880, 190)),
        ((614, 596), (600, 320)),
        ((648, 590), (680, 340)),
        ((600, 585), (590, 320)),
        ((956, 444), (1060, 220)),
        ((866, 390), (890, 190)),
        ((410, 284), (376, 170)),
        ((700, 275), (714, 190)),
    ],
}
# Etwa 70 Grad: weiter weg von der Senkrechten steckt kein Dart
MIN_DIRECTION_COSINE = 0.35


@pytest.mark.parametrize("name", CAMERAS)
def test_dart_direction_fits_recorded_darts(name):
    calibration = recorded_calibrations()[name]

    for number, (tip, rear) in enumerate(RECORDED_DARTS[name], start=1):
        along = np.subtract(rear, tip)
        cosine = calibration.dart_direction(tip) @ along / np.linalg.norm(along)

        assert cosine > MIN_DIRECTION_COSINE, f"dart-{number:02}"
