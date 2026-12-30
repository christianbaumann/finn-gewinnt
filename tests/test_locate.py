import math

import numpy as np
import pytest

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint, score_at
from finn_gewinnt.vision.locate import Confidence, locate

T20 = board.polar((board.TRIPLE_INNER_RADIUS + board.TRIPLE_OUTER_RADIUS) / 2, 0)


def line(tip: BoardPoint, degrees: float):
    """Linie, die aus Richtung degrees auf die Spitze zuläuft."""
    offset = board.polar(50, degrees)
    return BoardPoint(tip.x + offset.x, tip.y + offset.y), tip


def distance(a: BoardPoint, b: BoardPoint) -> float:
    return math.dist((a.x, a.y), (b.x, b.y))


def test_three_matching_lines_are_sure():
    hit = locate([line(T20, d) for d in (0, 120, 240)])

    assert distance(hit.point, T20) < 0.01
    assert (hit.cameras, hit.confidence) == (3, Confidence.SURE)


@pytest.mark.parametrize("wrong", range(3))
def test_one_wrong_line_is_ignored(wrong):
    lines = [line(T20, d) for d in (0, 120, 240)]
    lines[wrong] = line(BoardPoint(T20.x + 30, T20.y - 25), 75)

    hit = locate(lines)

    assert distance(hit.point, T20) < 0.01
    assert (hit.cameras, hit.confidence) == (2, Confidence.CLOSE)


def recorded(*lines):
    """Aufgezeichnete Linien als ((x, y) hinten, (x, y) Spitzenende)."""
    return [(BoardPoint(*tail), BoardPoint(*tip)) for tail, tip in lines]


# Künstliche Würfe, bei denen eine schiefe Achse den Schnitt aller drei ins falsche Feld zog
SKEWED = {
    "0 statt D15": recorded(
        ((192.63, -161.13), (150.2, -120.6)),
        ((216.8, -87.73), (155.87, -105.69)),
        ((150.36, -2.65), (144.84, -23.14)),
    ),
    "13 statt 6": recorded(
        ((179.6, -51.9), (145.3, -22.6)),
        ((166.6, 55.5), (109.9, 19.6)),
        ((100.2, 47.6), (108.6, 19.3)),
    ),
}


@pytest.mark.parametrize("name", SKEWED)
def test_matching_pair_beats_skewed_axis(name):
    hit = locate(SKEWED[name])

    assert score_at(hit.point).label == name.split()[0]
    assert (hit.cameras, hit.confidence) == (2, Confidence.CLOSE)


# Falsches Feld, aber kein Paar ist belegbar besser: dann wenigstens nicht "sicher"
@pytest.mark.parametrize(
    "lines",
    [
        recorded(
            ((-128.9, -296.4), (-98.4, -205.3)),
            ((-63.8, -126.2), (-80.4, -137.2)),
            ((-132.0, -127.6), (-85.0, -136.7)),
        ),
        recorded(
            ((-33.8, -24.0), (-30.8, 17.0)),
            ((20.7, 80.8), (-10.8, 46.0)),
            ((-88.8, 87.7), (-45.4, 50.3)),
        ),
    ],
    ids=["7 statt D7", "12 statt 9"],
)
def test_contradicting_lines_near_boundary_are_close(lines):
    assert locate(lines).confidence == Confidence.CLOSE


def shifted(point: BoardPoint, degrees: float, across: float):
    """Linie aus Richtung degrees, quer um across mm neben point."""
    offset = board.polar(across, degrees + 90)
    return line(BoardPoint(point.x + offset.x, point.y + offset.y), degrees)


def test_slightly_contradicting_lines_are_all_used():
    """Ein Paar liegt den Spitzenenden viel näher, die dritte passt aber noch."""
    offset = board.polar(40, 240)
    hidden = shifted(BoardPoint(T20.x + offset.x, T20.y + offset.y), 240, 2)

    assert locate([line(T20, 0), line(T20, 120), hidden]).cameras == 3


def test_contradicting_lines_without_better_pair_are_all_used():
    assert locate([shifted(T20, d, 5) for d in (0, 120, 240)]).cameras == 3


def contradicting_lines(across: float, off: float, third: float):
    """Alle drei liegen across mm neben T20. Die Spitzen der ersten beiden enden off mm neben
    ihrem Schnittpunkt, die der dritten third mm vor T20.
    """
    corner = math.sqrt(3) * across + off
    lines = []
    for degrees, along in ((0, -corner), (120, corner), (240, third)):
        offset = board.polar(along, degrees)
        lines.append(shifted(BoardPoint(T20.x + offset.x, T20.y + offset.y), degrees, across))
    return lines


# third 10 und 30: das Paar liegt den Spitzenenden etwa 1,5-mal und 2,2-mal näher
@pytest.mark.parametrize(("third", "cameras"), [(10, 3), (30, 2)])
def test_pair_has_to_be_clearly_closer_to_its_tips(third, cameras):
    assert locate(contradicting_lines(4, 10, third)).cameras == cameras


def test_lines_within_consistent_distance_are_all_used():
    assert locate(contradicting_lines(2.8, 1, 20)).cameras == 3


def test_contradiction_raises_distance_needed_for_sure():
    """4 mm von der Grenze reichen bei stimmigen Linien, nicht bei 3 mm Widerspruch."""
    point = board.polar(board.TRIPLE_OUTER_RADIUS - 4, 0)

    agreeing = locate([line(point, d) for d in (0, 120, 240)])
    contradicting = locate([shifted(point, d, 3) for d in (0, 120, 240)])

    assert agreeing.confidence == Confidence.SURE
    assert (contradicting.cameras, contradicting.confidence) == (3, Confidence.CLOSE)


def test_hidden_tip_does_not_move_point():
    short = line(BoardPoint(T20.x, T20.y + 25), 0)

    hit = locate([short, line(T20, 120), line(T20, 240)])

    assert distance(hit.point, T20) < 0.01


def test_nearly_parallel_lines_with_matching_tips_are_close():
    hit = locate([line(T20, 0), line(BoardPoint(T20.x + 2, T20.y), 5)])

    assert distance(hit.point, BoardPoint(T20.x + 1, T20.y)) < 0.01
    assert (hit.cameras, hit.confidence) == (2, Confidence.CLOSE)


def test_nearly_parallel_lines_with_one_hidden_tip_are_close():
    """Eine Kamera sieht die Spitze nicht, ihr sichtbares Ende liegt weiter hinten."""
    hit = locate([line(T20, 0), line(BoardPoint(T20.x, T20.y + 15), 5)])

    assert distance(hit.point, BoardPoint(T20.x, T20.y + 7.5)) < 0.01
    assert (hit.cameras, hit.confidence) == (2, Confidence.CLOSE)


@pytest.mark.parametrize("degrees", [5, 185], ids=["gleiche Richtung", "gegenläufig"])
def test_nearly_parallel_lines_with_tips_close_to_the_limit_are_close(degrees):
    hit = locate([line(T20, 0), line(BoardPoint(T20.x, T20.y + 28), degrees)])

    assert distance(hit.point, BoardPoint(T20.x, T20.y + 14)) < 0.01


def test_near_boundary_is_close():
    point = board.polar(board.TRIPLE_OUTER_RADIUS - 1, 0)

    assert locate([line(point, d) for d in (0, 120, 240)]).confidence == Confidence.CLOSE


@pytest.mark.parametrize(
    "lines",
    [
        [],
        [line(T20, 0)],
        [line(T20, 0), line(BoardPoint(T20.x, T20.y - 32), 5)],
        [line(T20, 90), line(BoardPoint(T20.x, T20.y + 40), 270)],
        [line(BoardPoint(0, 400), 0), line(BoardPoint(0, 400), 90)],
    ],
    ids=["keine", "eine", "fast parallel", "parallel", "neben der Scheibe"],
)
def test_without_two_usable_lines_there_is_no_hit(lines):
    assert locate(lines) is None


# Zwei Kameras schauen schräg auf den Dart in T20, der zur dritten hin geneigt ist
PAIR_CAMERAS = [np.array((-100.0, -400.0, 300.0)), np.array((400.0, -100.0, 300.0))]
DART = np.array((0.0, -0.6, 0.8))


def seen(camera: np.ndarray, tip: BoardPoint):
    """Linie, die eine Kamera von einem Dart in Richtung DART sieht."""
    above = np.array((tip.x, tip.y, 0)) + 100 * DART
    x, y, _ = camera + (above - camera) * camera[2] / (camera[2] - above[2])
    return BoardPoint(float(x), float(y)), tip


def lengthwise_camera(degrees: float, tip: BoardPoint = T20) -> np.ndarray:
    """Kamera, die um degrees neben der Dartachse auf die Spitze bei tip schaut."""
    angle = math.radians(degrees)
    side = np.array((math.sin(angle), 0, 0))
    return np.array((tip.x, tip.y, 0)) + 500 * (math.cos(angle) * DART + side)


def lengthwise_throw(across=-5.0, degrees=10.0, tip=T20, back=15.0):
    """Linien und Kameraorte. Die Linien des Paars enden back mm vor der Spitze, die dritte
    liegt across mm neben ihr.
    """
    lines = []
    for camera in PAIR_CAMERAS:
        tail, end = seen(camera, tip)
        step = back / distance(tail, end)
        short = BoardPoint(end.x + step * (tail.x - end.x), end.y + step * (tail.y - end.y))
        lines.append((tail, short))
    lines.append(shifted(tip, 90, across))
    return lines, [*PAIR_CAMERAS, lengthwise_camera(degrees, tip)]


# Knapp am Draht zur 1, die dritte Linie zieht den Schnitt aller drei darüber
NEAR_WIRE = board.polar(60, 8.95)


@pytest.mark.parametrize("third", range(3))
def test_contradicting_line_of_lengthwise_camera_is_dropped(third):
    lines, cameras = lengthwise_throw(tip=NEAR_WIRE)
    lines.insert(third, lines.pop())
    cameras.insert(third, cameras.pop())

    hit = locate(lines, cameras)

    assert score_at(locate(lines).point).label == "1"
    assert locate(lines).cameras == 3
    assert distance(hit.point, NEAR_WIRE) < 0.01
    assert (hit.cameras, hit.confidence) == (2, Confidence.CLOSE)


def test_order_of_pair_does_not_matter():
    """Vertauscht zeigt die berechnete Dartachse in die Gegenrichtung."""
    lines, cameras = lengthwise_throw(tip=NEAR_WIRE)
    for items in (lines, cameras):
        items[0], items[1] = items[1], items[0]

    assert locate(lines, cameras).cameras == 2


def test_rule_needs_exactly_three_cameras():
    lines, cameras = lengthwise_throw(tip=NEAR_WIRE)
    lines.append(lines[0])
    cameras.append(cameras[0])

    assert locate(lines, cameras) == locate(lines)
    assert locate(lines[:2], cameras[:2]) == locate(lines[:2])


@pytest.mark.parametrize(("degrees", "cameras_used"), [(19, 2), (21, 3)])
def test_only_nearly_lengthwise_camera_is_dropped(degrees, cameras_used):
    assert locate(*lengthwise_throw(degrees=degrees, tip=NEAR_WIRE)).cameras == cameras_used


@pytest.mark.parametrize(("across", "cameras_used"), [(-3.1, 2), (-2.9, 3)])
def test_lengthwise_camera_is_kept_without_contradiction(across, cameras_used):
    assert locate(*lengthwise_throw(across, tip=NEAR_WIRE)).cameras == cameras_used


def test_unchanged_field_keeps_status():
    lines, cameras = lengthwise_throw(across=-4, tip=board.polar(60, 0))

    hit = locate(lines, cameras)

    assert hit == locate(lines)
    assert (hit.cameras, hit.confidence) == (3, Confidence.SURE)


# Die Enden liegen im Mittel back vom Schnitt des Paars
@pytest.mark.parametrize(("back", "cameras_used"), [(29, 2), (31, 3)])
def test_pair_has_to_end_close_to_its_tips(back, cameras_used):
    lines, cameras = lengthwise_throw(tip=NEAR_WIRE, back=back)

    assert locate(lines, cameras).cameras == cameras_used


@pytest.mark.parametrize("unknown", range(3))
def test_unknown_camera_position_changes_nothing(unknown):
    lines, cameras = lengthwise_throw(tip=NEAR_WIRE)
    cameras[unknown] = None

    assert locate(lines, cameras) == locate(lines)


def test_coinciding_view_planes_give_no_dart_axis():
    """Beide Kameras sehen dieselbe Linie aus derselben Ebene: keine Achse im Raum."""
    lines = [line(T20, 0), line(T20, 0), shifted(T20, 90, 8)]
    cameras = [
        np.array((0.0, 0.0, 300.0)),
        np.array((0.0, 200.0, 500.0)),
        np.array((T20.x, T20.y, 400.0)),
    ]

    assert locate(lines, cameras) == locate(lines)


def reaching_out(end: float, at: float):
    """Zwei Linien, die sich at mm neben der Mitte schneiden, eine endet erst bei end mm."""
    point, far = board.polar(at, 0), board.polar(end, 0)
    return [line(far, 0), line(point, 90)]


# Grenzen: Ende 255,5 mm, Schnittpunkt 186 mm von der Mitte
@pytest.mark.parametrize(
    ("end", "at", "found"),
    [(255, 150, True), (256, 150, False), (256, 185, False), (256, 187, True)],
)
def test_pair_ending_far_off_the_board_gives_no_hit_in_the_scoring(end, at, found):
    assert (locate(reaching_out(end, at)) is not None) == found


def test_one_far_end_among_three_matching_lines_counts():
    lines = [*reaching_out(256, 150), line(board.polar(150, 0), 45)]

    assert locate(lines).cameras == 3
