import math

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
