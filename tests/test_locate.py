import math

import pytest

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint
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
def test_nearly_parallel_lines_with_tips_a_field_width_apart_are_close(degrees):
    hit = locate([line(T20, 0), line(BoardPoint(T20.x, T20.y + 24), degrees)])

    assert distance(hit.point, BoardPoint(T20.x, T20.y + 12)) < 0.01


def test_near_boundary_is_close():
    point = board.polar(board.TRIPLE_OUTER_RADIUS - 1, 0)

    assert locate([line(point, d) for d in (0, 120, 240)]).confidence == Confidence.CLOSE


@pytest.mark.parametrize(
    "lines",
    [
        [],
        [line(T20, 0)],
        [line(T20, 0), line(BoardPoint(T20.x, T20.y - 40), 5)],
        [line(T20, 90), line(BoardPoint(T20.x, T20.y + 40), 270)],
        [line(BoardPoint(0, 400), 0), line(BoardPoint(0, 400), 90)],
    ],
    ids=["keine", "eine", "fast parallel", "parallel", "neben der Scheibe"],
)
def test_without_two_usable_lines_there_is_no_hit(lines):
    assert locate(lines) is None
