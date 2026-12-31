"""Checkout-Vorschlag: ein Weg vom Rest zum Ausmachen mit den verbleibenden Darts."""

from functools import cache
from itertools import combinations_with_replacement

from finn_gewinnt.domain.board import BULL_POINTS, OUTER_BULL_POINTS, SECTORS, Score
from finn_gewinnt.domain.turn import MAX_DARTS

_NUMBERS = sorted(SECTORS, reverse=True)
_BULL = Score("BULL", BULL_POINTS)
_PREFERRED_DOUBLES = (20, 16, 8, 18, 12, 10, 4, 14, 6, 2, 19, 17, 15, 13, 11, 9, 7, 5, 3, 1)
_DOUBLES = (*(Score(f"D{n}", 2 * n) for n in _PREFERRED_DOUBLES), _BULL)

_SINGLES = (*(Score(str(n), n) for n in _NUMBERS), Score("25", OUTER_BULL_POINTS))
_TRIPLES = tuple(Score(f"T{n}", 3 * n) for n in _NUMBERS)
_SETUP_FIELDS = (*_SINGLES, *_TRIPLES)
# Single Out: in der Reihenfolge, wie leicht sich damit ausmachen lässt
_ANY_FINISH = (_SINGLES, _DOUBLES, _TRIPLES)

# Kleinere Felder stellt man nur, wenn es nicht anders geht
_MIN_SINGLE = 8  # nur über dem höchsten Double, darunter stellt man auch mit 1 oder 3
_MIN_TRIPLE = 10
_HIGHEST_DOUBLE = 40
# Von drei Darts stellt der erste üblicherweise mit T20 oder T19
_BIG_TRIPLES = _TRIPLES[:2]


@cache
def suggest_checkout(
    rest: int, darts: int = MAX_DARTS, double_out: bool = True
) -> tuple[Score, ...] | None:
    """Der übliche Weg mit möglichst wenigen Darts, sonst None."""
    finishers = _DOUBLES if double_out else tuple(f for group in _ANY_FINISH for f in group)
    preference = _preference if double_out else _single_out_preference
    for count in range(darts):
        ways = [
            (*_high_first(setup), last)
            for setup in combinations_with_replacement(_SETUP_FIELDS, count)
            for last in finishers
            if sum(field.points for field in setup) + last.points == rest
        ]
        if ways:
            return min(ways, key=lambda way: preference(rest, way))
    return None


def _single_out_preference(rest: int, way: tuple[Score, ...]) -> tuple:
    *setup, last = way
    return (
        next(rank for rank, group in enumerate(_ANY_FINISH) if last in group),
        sum(field in _TRIPLES for field in setup),
        [-field.points for field in setup],
    )


def _high_first(setup: tuple[Score, ...]) -> list[Score]:
    return sorted(setup, key=lambda field: field.points, reverse=True)


def _unusual(rest: int, field: Score) -> bool:
    if field in _TRIPLES:
        return field.points < 3 * _MIN_TRIPLE
    return rest > _HIGHEST_DOUBLE and field.points < _MIN_SINGLE


def _preference(rest: int, way: tuple[Score, ...]) -> tuple:
    """Kleiner ist besser, die Kriterien zählen in dieser Reihenfolge."""
    *setup, double = way
    return (
        any(_unusual(rest, field) for field in setup),
        len(setup) == 2 and setup[0] not in _BIG_TRIPLES,
        _DOUBLES.index(double),
        sum(field in _TRIPLES for field in setup),
        [-field.points for field in setup],
    )
