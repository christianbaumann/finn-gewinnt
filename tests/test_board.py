import math

import pytest

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint, Score, polar, score_at

SINGLE_INNER = 60
SINGLE_OUTER = 135
TRIPLE = (board.TRIPLE_INNER_RADIUS + board.TRIPLE_OUTER_RADIUS) / 2
DOUBLE = (board.DOUBLE_INNER_RADIUS + board.DOUBLE_OUTER_RADIUS) / 2
EDGE = 0.01


@pytest.mark.parametrize("position,sector", list(enumerate(board.SECTORS)))
def test_every_sector_in_all_rings(position, sector):
    degrees = position * board.SECTOR_DEGREES

    assert score_at(polar(SINGLE_INNER, degrees)) == Score(str(sector), sector)
    assert score_at(polar(SINGLE_OUTER, degrees)) == Score(str(sector), sector)
    assert score_at(polar(TRIPLE, degrees)) == Score(f"T{sector}", 3 * sector)
    assert score_at(polar(DOUBLE, degrees)) == Score(f"D{sector}", 2 * sector)


@pytest.mark.parametrize("position", range(20))
def test_sector_boundaries(position):
    wire = (position + 0.5) * board.SECTOR_DEGREES

    assert score_at(polar(SINGLE_OUTER, wire - EDGE)).points == board.SECTORS[position]
    assert score_at(polar(SINGLE_OUTER, wire + EDGE)).points == board.SECTORS[(position + 1) % 20]


@pytest.mark.parametrize(
    "radius,inside,outside",
    [
        (board.BULL_RADIUS, "BULL", "25"),
        (board.OUTER_BULL_RADIUS, "25", "20"),
        (board.TRIPLE_INNER_RADIUS, "20", "T20"),
        (board.TRIPLE_OUTER_RADIUS, "T20", "20"),
        (board.DOUBLE_INNER_RADIUS, "20", "D20"),
        (board.DOUBLE_OUTER_RADIUS, "D20", "0"),
    ],
)
def test_ring_boundaries(radius, inside, outside):
    assert score_at(BoardPoint(0, radius - EDGE)).label == inside
    assert score_at(BoardPoint(0, radius + EDGE)).label == outside


@pytest.mark.parametrize(
    "radius,inner,outer",
    [
        (10, False, False),
        (60, True, False),
        (TRIPLE, False, False),
        (135, False, True),
        (DOUBLE, False, False),
        (200, False, False),
    ],
)
def test_inner_and_outer_single(radius, inner, outer):
    point = polar(radius, 0)

    assert (board.is_inner_single(point), board.is_outer_single(point)) == (inner, outer)


def test_points_of_bull_and_miss():
    assert score_at(BoardPoint(0, 0)) == Score("BULL", 50)
    assert score_at(BoardPoint(10, 0)) == Score("25", 25)
    assert score_at(BoardPoint(300, 300)) == Score("0", 0)


@pytest.mark.parametrize(
    "radius,degrees,distance",
    [
        (0, 0, board.BULL_RADIUS),
        (board.TRIPLE_OUTER_RADIUS + 2, 0, 2),
        (130, 0, 130 * math.sin(math.radians(9))),
        (130, 8, 130 * math.sin(math.radians(1))),
        (board.DOUBLE_OUTER_RADIUS + 3, 9, 3),
    ],
)
def test_boundary_distance(radius, degrees, distance):
    assert board.boundary_distance(board.polar(radius, degrees)) == pytest.approx(distance)
