import hashlib
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest
from sequence import calibrations, throw

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint, score_at
from finn_gewinnt.image_file import read_image
from finn_gewinnt.vision.camera import camera_from
from finn_gewinnt.vision.placement import Placement
from finn_gewinnt.vision.scene import recognize
from tools.synth import compose
from tools.synth.compose import render_throw, shadow
from tools.synth.model import REFERENCE_DART

CALIBRATIONS = calibrations()
# Die leere Scheibe vor dem ersten Wurf
EMPTY = throw(1, "before")


def dart(radius, degrees, tilt=10, lean=340, spec=REFERENCE_DART):
    return spec, Placement(board.polar(radius, degrees), tilt, lean, 20)


def changes(first, second):
    """Größter Farbunterschied je Pixel."""
    return np.abs(first.astype(int) - second).max(axis=2)


@pytest.fixture
def mi():
    mitsuba = pytest.importorskip("mitsuba", reason="Gruppe synth fehlt")
    mitsuba.set_variant(compose.VARIANT)
    return mitsuba


def test_without_darts_only_noise_is_added():
    before = render_throw(EMPTY, CALIBRATIONS, [], seed=1)
    after = render_throw(EMPTY, CALIBRATIONS, [], seed=2)

    for name, photo in EMPTY.items():
        inside = (photo > 20).all(axis=2) & (photo < 235).all(axis=2)
        noise = before[name][inside].astype(int) - photo[inside]
        assert noise.std() == pytest.approx(compose.NOISE_STD, abs=0.3)
        assert abs(noise.mean()) < 0.2
        assert changes(before[name], after[name])[inside].mean() > 2
    found = recognize(before, after, before, CALIBRATIONS, list(CALIBRATIONS))
    assert found.hit is None
    assert not found.axes


def test_noise_follows_the_seed_and_differs_between_cameras():
    photos = dict.fromkeys(CALIBRATIONS, np.full((720, 1280, 3), 128, np.uint8))

    first = render_throw(photos, CALIBRATIONS, [], seed=1)
    again = render_throw(photos, CALIBRATIONS, [], seed=1)
    other = render_throw(photos, CALIBRATIONS, [])

    assert all((first[n] == again[n]).all() for n in photos)
    assert (first["cam1"] != other["cam1"]).any()
    assert (first["cam1"] != first["cam2"]).any()


def test_noise_is_shared_between_channels_and_neighbours():
    photos = dict.fromkeys(CALIBRATIONS, np.full((720, 1280, 3), 128, np.uint8))

    noise = render_throw(photos, CALIBRATIONS, [], seed=1)["cam1"].astype(float) - 128

    blue, green, red = noise.reshape(-1, 3).T
    for first, second in ((blue, green), (blue, red), (green, red)):
        assert 0.5 < np.corrcoef(first, second)[0, 1] < 0.7
    assert 0.6 < np.corrcoef(noise[:, :-1, 0].ravel(), noise[:, 1:, 0].ravel())[0, 1] < 0.8


def shadow_on_board(darts, name="cam1"):
    """Schatten auf die Scheibe zurückgerechnet: Punkte in mm mit ihrem Anteil."""
    calibration = CALIBRATIONS[name]
    mask = shadow(calibration, darts)
    rows, cols = np.nonzero(mask)
    return calibration.unproject(np.c_[cols, rows].astype(float)), mask[rows, cols]


@pytest.mark.parametrize("name", CALIBRATIONS)
def test_shadow_falls_from_the_tip_away_from_the_light(name):
    points, weights = shadow_on_board([dart(0, 0, tilt=0)], name)
    center = (points * weights[:, None]).sum(0) / weights.sum()

    # Ein senkrechter Dart wirft ihn gegen LIGHT_SLOPE, hier nach unten
    direction = np.array(compose.LIGHT_SLOPE) / np.linalg.norm(compose.LIGHT_SLOPE)
    assert center @ direction > 40
    assert abs(center @ (-direction[1], direction[0])) < 4
    assert (points[weights > 0.5] @ direction).min() > -2


def test_shadow_of_an_upright_dart_falls_towards_the_3():
    points, weights = shadow_on_board([dart(0, 0, tilt=0)])
    x, y = (points * weights[:, None]).sum(0) / weights.sum()

    # Die 3 liegt unten
    assert y < -40
    assert abs(x) < 15
    assert points[weights > 0.5][:, 1].max() < 2


def test_below_the_board_the_shadow_is_cut_off():
    # Ganz unter der Scheibe: ohne Kappen fiele der Schatten vom Licht weg nach oben
    points, _ = shadow_on_board([dart(0, 0, tilt=180)])

    assert len(points)
    assert np.linalg.norm(points, axis=1).max() < 30


def test_two_darts_shade_more_than_one_and_nothing_leaves_the_board():
    one, two = (shadow(CALIBRATIONS["cam1"], [dart(100, d) for d in ds]) for ds in ((0,), (0, 90)))
    rim, _ = shadow_on_board([dart(215, 180)])

    assert two.sum() > 1.8 * one.sum()
    assert np.linalg.norm(rim, axis=1).max() < board.BOARD_RADIUS + 2


def render(mi, shapes, name="cam1"):
    camera = camera_from(CALIBRATIONS[name])
    return compose._render(mi, camera, shapes, (0, 0, *camera.size))


@pytest.mark.parametrize("name", CALIBRATIONS)
def test_dart_is_lit_from_the_side_of_the_20(mi, monkeypatch, name):
    monkeypatch.setattr(compose, "AMBIENT_RADIANCE", (0.0, 0.0, 0.0))
    camera = camera_from(CALIBRATIONS[name])
    center = np.array((0.0, 0.0, 30.0))
    ball = {"ball": {"type": "sphere", "center": center.tolist(), "radius": 20.0}}

    color, alpha = compose._render(mi, camera, ball, (0, 0, *camera.size))

    rows, cols = np.indices(alpha.shape[:2])
    light, cover = color.sum(axis=2), alpha[..., 0]
    shift = [
        (v * light).sum() / light.sum() - (v * cover).sum() / cover.sum() for v in (cols, rows)
    ]
    # Licht von der 20 und von vorn, davon was quer zur Blickrichtung liegt
    toward = camera.position - center
    toward /= np.linalg.norm(toward)
    lit = np.array((0.0, 1.0, 1.0)) / np.sqrt(2)
    across = lit - (lit @ toward) * toward
    start, end = camera.project(np.array([center, center + 20 * across]))
    expected = end - start
    assert shift @ expected / np.linalg.norm(shift) / np.linalg.norm(expected) > 0.7


def test_edges_of_the_dart_are_blurred(mi, monkeypatch):
    photos = dict.fromkeys(CALIBRATIONS, np.full((720, 1280, 3), 200, np.uint8))
    monkeypatch.setattr(compose, "NOISE_STD", 0.0)
    monkeypatch.setattr(compose, "SHADOW_STRENGTH", 0.0)

    def steepest():
        image = render_throw(photos, CALIBRATIONS, [dart(50, 10)], seed=1)["cam1"]
        return np.percentile(np.abs(np.diff(image[..., 1].astype(int), axis=1)), 99.99)

    blurred = steepest()
    monkeypatch.setattr(compose, "DART_BLUR_PX", 0.001)

    assert blurred < 0.8 * steepest()


def plain_photo(black):
    photo = np.full((720, 1280, 3), 200, np.uint8)
    # Ein dunkler Streifen weit weg vom Dart gibt den Schwarzpunkt vor
    photo[:60] = black
    return photo


def test_black_of_the_dart_is_the_black_of_the_photo(mi, monkeypatch):
    monkeypatch.setattr(compose, "NOISE_STD", 0.0)
    monkeypatch.setattr(compose, "SHADOW_STRENGTH", 0.0)

    def darkest(black):
        photos = dict.fromkeys(CALIBRATIONS, plain_photo(black))
        image = render_throw(photos, CALIBRATIONS, [dart(50, 10)], seed=1)["cam1"]
        return image[100:].reshape(-1, 3).astype(int)

    # Reines Schwarz zählte als Rand des Zuschnitts
    neutral, violet = darkest((1, 1, 1)), darkest((50, 20, 30))
    shaft = neutral.sum(axis=1) < 100  # Deckende dunkle Teile

    assert shaft.sum() > 30
    lift = (violet - neutral)[shaft].mean(axis=0)
    assert lift == pytest.approx((48, 18, 28), abs=4)


def test_black_of_the_photo_ignores_what_was_cut_off():
    photo = np.zeros((720, 1280, 3), np.uint8)
    photo[100:600, 200:1000] = 200
    photo[100:140, 200:1000] = (40, 20, 30)

    assert compose._black_point(photo) == pytest.approx((40, 20, 30))


def test_bright_parts_are_lifted_less_than_dark_ones(mi, monkeypatch):
    monkeypatch.setattr(compose, "NOISE_STD", 0.0)
    monkeypatch.setattr(compose, "SHADOW_STRENGTH", 0.0)
    white = replace(REFERENCE_DART, flight_pattern="plain", flight_color="#ffffff")

    def image(black):
        photos = dict.fromkeys(CALIBRATIONS, plain_photo(black))
        rendered = render_throw(photos, CALIBRATIONS, [dart(50, 10, spec=white)], seed=1)
        return rendered["cam1"][100:].reshape(-1, 3).astype(int)

    neutral, violet = image((1, 1, 1)), image((50, 20, 30))
    bright = (neutral[:, 0] > 215) & (np.abs(neutral - 200).max(axis=1) > 5)

    assert bright.sum() > 100
    assert (violet - neutral)[bright, 0].mean() < 10


def test_unknown_camera_name_gets_the_plain_blur(mi):
    photos = {"links": EMPTY["cam1"]}

    result = render_throw(photos, {"links": CALIBRATIONS["cam1"]}, [dart(50, 10)], seed=1)

    assert (result["links"] != photos["links"]).any()


def test_each_camera_has_its_own_blur(mi, monkeypatch):
    monkeypatch.setattr(compose, "NOISE_STD", 0.0)
    monkeypatch.setattr(compose, "SHADOW_STRENGTH", 0.0)
    photos = dict.fromkeys(CALIBRATIONS, plain_photo((0, 0, 0)))

    def steepness(factor):
        monkeypatch.setattr(compose, "CAMERA_BLUR", {"cam2": factor})
        images = render_throw(photos, CALIBRATIONS, [dart(50, 10)], seed=1)
        return {
            n: np.percentile(np.abs(np.diff(i[100:, :, 1].astype(int), axis=1)), 99.99)
            for n, i in images.items()
        }

    sharp, soft = steepness(1.0), steepness(3.0)

    assert soft["cam2"] < 0.8 * sharp["cam2"]
    assert soft["cam1"] == sharp["cam1"]


def test_bright_spots_keep_the_mean_of_the_ambient_light(mi):
    sky = np.array(compose._sky(mi)["bitmap"])
    weight = np.sin((np.arange(len(sky)) + 0.5) / len(sky) * np.pi)

    mean = np.average(sky.mean(axis=1), axis=0, weights=weight)

    assert mean == pytest.approx(compose.AMBIENT_RADIANCE, rel=0.01)
    assert sky.max() > 4 * mean.max()


@pytest.mark.parametrize("name", CALIBRATIONS)
def test_rendered_points_of_the_board_land_where_the_calibration_says(mi, name):
    camera, calibration = camera_from(CALIBRATIONS[name]), CALIBRATIONS[name]
    for point in ((0.0, 0.0), (120.0, 90.0), (-60.0, -70.0)):
        x, y = calibration.project(np.array([point]))[0]
        box = (int(x) - 20, int(y) - 20, int(x) + 20, int(y) + 20)
        dot = {"dot": {"type": "sphere", "center": [*point, 0.0], "radius": 2.0}}

        _, alpha = compose._render(mi, camera, dot, box)

        rows, cols = np.indices(alpha.shape[:2])
        weight = alpha[..., 0] / alpha.sum()
        found = ((cols * weight).sum() + box[0], (rows * weight).sum() + box[1])
        assert found == pytest.approx((x, y), abs=0.5)


def test_nearer_dart_hides_the_farther_one(mi):
    red = replace(REFERENCE_DART, flight_pattern="plain", flight_color="#e01010")
    green = replace(red, flight_color="#10e010")
    toward = camera_from(CALIBRATIONS["cam1"]).position[:2]
    step = 8 * toward / np.linalg.norm(toward)
    far = red, Placement(BoardPoint(0, 0), 0, 0, 45)
    near = green, Placement(BoardPoint(*step), 0, 0, 45)

    def cover(darts):
        shapes = {}
        for number, (spec, placement) in enumerate(darts):
            shapes |= compose.mitsuba_shapes(spec, placement, f"dart{number}")
        color, alpha = render(mi, shapes)
        return color.astype(int), alpha[..., 0] > 0.99

    (_, far_solid), (near_color, near_solid), (both, _) = (
        cover(d) for d in ([far], [near], [far, near])
    )
    overlap = far_solid & near_solid & (near_color[..., 1] > near_color[..., 2] + 40)

    assert overlap.sum() > 100
    assert (both[overlap][:, 1] > both[overlap][:, 2]).mean() > 0.95


# Bei D14 sieht cam1 nur einen Stummel des dunklen Barrels am Zuschnitt, das ergibt keine Achse
@pytest.mark.parametrize(
    "radius, degrees, field, cameras",
    [
        (103, 0, "T20", 3),
        (60, 90, "6", 3),
        (134, 200, "19", 3),
        (165, 288, "D14", 2),
        (12, 45, "25", 3),
    ],
)
def test_single_dart_is_recognized_in_its_field(mi, radius, degrees, field, cameras):
    target = dart(radius, degrees)
    before = render_throw(EMPTY, CALIBRATIONS, [], seed=1)
    after = render_throw(EMPTY, CALIBRATIONS, [target], seed=2)

    found = recognize(before, after, before, CALIBRATIONS, list(CALIBRATIONS))

    assert score_at(target[1].point).label == field
    assert score_at(found.hit.point).label == field
    assert found.hit.cameras >= cameras
    offset = np.subtract(
        (found.hit.point.x, found.hit.point.y), (target[1].point.x, target[1].point.y)
    )
    assert np.linalg.norm(offset) < 2


def test_photo_stays_outside_of_darts_and_shadows(mi):
    darts = [dart(100, 0), dart(100, 180)]
    empty = render_throw(EMPTY, CALIBRATIONS, [], seed=1)
    result = render_throw(EMPTY, CALIBRATIONS, darts, seed=1)

    for name, calibration in CALIBRATIONS.items():
        changed = changes(empty[name], result[name]) > 0
        assert changed.mean() < 0.1
        # Beide Darts sind im Bild, über dem Einstich und nicht nur als Schatten
        for _, placement in darts:
            tip = placement.to_board(np.array([(0.0, 0.0, 30.0)]))
            x, y = camera_from(calibration).project(tip)[0].astype(int)
            assert changes(empty[name], result[name])[y - 4 : y + 5, x - 4 : x + 5].max() > 30


def digest(seed):
    images = render_throw(EMPTY, CALIBRATIONS, [dart(50, 10)], seed=seed)
    return hashlib.sha256(b"".join(images[name].tobytes() for name in sorted(images))).hexdigest()


def test_same_seed_gives_same_images_in_every_process(mi):
    tests = Path(__file__).parent
    environment = os.environ | {"PYTHONPATH": os.pathsep.join([str(tests.parent), str(tests)])}
    command = [sys.executable, "-c", "import test_synth_compose as t; print(t.digest(3))"]
    others = [
        subprocess.run(command, env=environment, capture_output=True, text=True, check=True)
        for _ in range(2)
    ]

    assert {digest(3), digest(3), *(o.stdout.strip() for o in others)} == {digest(3)}
    assert digest(4) != digest(3)


def outside_of_crop(number=1):
    """Je Kamera, wo die gespeicherte Aufnahme kein Bild hat."""
    folder = Path(__file__).parent / "fixtures" / f"dart-{number:02}"
    cameras = json.loads((folder / "meta.json").read_text(encoding="utf-8"))["cameras"]
    result = {}
    for name, camera in cameras.items():
        (x, y), (width, height) = camera["crop_offset"], camera["original_size"]
        rows, cols = read_image(folder / f"{name}-before.png").shape[:2]
        result[name] = np.ones((height, width), bool)
        result[name][y : y + rows, x : x + cols] = False
    return result


def test_cut_off_part_of_the_photo_stays_black(mi):
    target = dart(103, 0)
    outside = outside_of_crop()

    result = render_throw(EMPTY, CALIBRATIONS, [target], seed=1)

    # Sonst prüfte der Test nichts: Die Flights ragen über den Zuschnitt hinaus
    flights = target[1].to_board(np.array([(0.0, 0.0, REFERENCE_DART.length - 20)]))
    seen = {n: camera_from(c).project(flights)[0].astype(int) for n, c in CALIBRATIONS.items()}
    assert any(outside[n][y, x] for n, (x, y) in seen.items() if 0 <= x < 1280 and 0 <= y < 720)
    for name, image in result.items():
        assert outside[name].any()
        assert not image[outside[name]].any()


def test_dark_parts_inside_the_photo_are_not_taken_for_the_crop():
    photo = np.zeros((720, 1280, 3), np.uint8)
    photo[100:600, 200:1000] = 120
    # Schwarze und fast schwarze Stellen, auch am Rand des Fotos
    photo[100:300, 200:400] = 0
    photo[400:600, 700:1000] = 4
    photos = dict.fromkeys(CALIBRATIONS, photo)

    result = render_throw(photos, CALIBRATIONS, [], seed=1)

    for image in result.values():
        for dark in (np.s_[150:250, 250:350], np.s_[450:550, 750:950]):
            assert (image[dark] != photo[dark]).mean() > 0.2
        assert (image[..., 0] != photo[..., 0])[:100].sum() == 0
        assert (image != photo)[:, 1000:].sum() == 0


def aside(line, other):
    """Winkel in Grad zwischen zwei Bildlinien und größter Abstand der zweiten von der ersten."""
    (start, end), (first, second) = np.array(line), np.array(other)
    along = (end - start) / np.linalg.norm(end - start)
    across = np.array((-along[1], along[0]))
    direction = (second - first) / np.linalg.norm(second - first)
    angle = np.degrees(np.arccos(min(along @ direction, 1)))
    return angle, max(abs((first - start) @ across), abs((second - start) @ across))


# Echte Würfe mit Einstich, Neigung, Richtung und Drehung, aus ihren Bildern geschätzt
@pytest.mark.parametrize(
    "number, point, tilt, lean, spin",
    [
        (2, (161.7, -1.8), 5.5, 356.8, 60),
        (6, (-163.8, -5.6), 30.0, 87.9, 0),
        (7, (3.9, 103.2), 2.4, 27.0, 0),
        (11, (-104.4, -4.9), 4.5, 83.3, 60),
        (13, (-38.0, -101.5), 9.7, 228.4, 30),
    ],
)
def test_rebuilt_dart_lies_on_the_axis_of_the_real_one(mi, number, point, tilt, lean, spin):
    before, after = throw(number, "before"), throw(number, "after")
    empty = throw(number - (number - 1) % 3, "before")
    placement = Placement(BoardPoint(*point), tilt, lean, spin)
    rebuilt = render_throw(before, CALIBRATIONS, [(REFERENCE_DART, placement)], seed=1)

    real, synthetic = (
        recognize(before, image, empty, CALIBRATIONS, list(CALIBRATIONS))
        for image in (after, rebuilt)
    )

    assert len(synthetic.axes) == len(real.axes) == len(CALIBRATIONS)
    for name, axis in real.axes.items():
        angle, offset = aside(axis, synthetic.axes[name])
        assert angle < 3, name
        assert offset < 4, name


def test_photo_is_darkened_in_the_shadow(mi):
    photos = dict.fromkeys(CALIBRATIONS, np.full((720, 1280, 3), 200, np.uint8))
    darts = [dart(50, 10, tilt=25)]

    result = render_throw(photos, CALIBRATIONS, darts, seed=1)

    for name, calibration in CALIBRATIONS.items():
        camera = camera_from(calibration)
        body = np.zeros((720, 1280), np.uint8)
        for points, _ in compose._outlines(darts):
            hull = cv2.convexHull(camera.project(points).astype(np.float32))
            cv2.fillConvexPoly(body, hull[:, 0].astype(np.int32), 1)
        # Neben dem Dart sieht man nur das Foto, im Schatten dunkler
        mask = shadow(calibration, darts)
        near = cv2.dilate(body, np.ones((9, 9))).astype(bool)
        beside = (mask > 0.3) & ~near
        assert beside.sum() > 100
        expected = 200 * (1 - compose.SHADOW_STRENGTH * mask[beside])
        assert result[name][beside].mean() == pytest.approx(expected.mean(), abs=2)
        # Deutlich dunkler als das Foto daneben
        assert result[name][beside].mean() < 180
