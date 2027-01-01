import pytest

from finn_gewinnt.domain.board import polar
from finn_gewinnt.domain.turn import (
    MAX_DARTS,
    Confidence,
    Correction,
    Dart,
    Turn,
    UnknownDartError,
)


def test_sums_up_to_three_darts():
    bull = Dart(polar(0, 0), 3, Confidence.SURE)
    turn = Turn()
    for _ in range(MAX_DARTS + 1):
        turn = turn.add(bull)

    assert turn.full
    assert len(turn.darts) == MAX_DARTS
    assert turn.total == 150


def test_unlocated_dart_counts_without_points():
    turn = Turn().add(Dart())

    assert len(turn.darts) == 1
    assert turn.total == 0
    assert turn.darts[0].score is None


def test_only_a_used_turn_is_followed_by_the_next():
    assert Turn().following() == Turn()
    assert Turn(1, (Dart(),)).following() == Turn(2)


def test_correction_removes_the_hint():
    bull = Dart(polar(0, 0), 3, Confidence.CLOSE, check=True)
    turn = Turn().add(bull).add(bull)

    corrected = turn.correct(0, Correction(polar(0, 0)))

    assert [dart.check for dart in corrected.darts] == [False, True]


def test_correction_changes_score_and_keeps_recognized_point():
    bull = polar(0, 0)
    turn = Turn().add(Dart(bull, 3, Confidence.SURE))

    corrected = turn.correct(0, Correction(polar(165, 0)))

    assert (corrected.darts[0].score.label, corrected.total) == ("D20", 40)
    assert corrected.darts[0].point == bull


def test_bounce_scores_zero():
    turn = Turn().add(Dart(polar(0, 0))).correct(0, Correction())

    assert (turn.darts[0].score.label, turn.total) == ("0", 0)


def test_removes_dart_and_rejects_unknown_index():
    turn = Turn().add(Dart()).add(Dart(polar(0, 0)))

    assert turn.remove(0).total == 50
    for index in (-1, 2):
        with pytest.raises(UnknownDartError):
            turn.remove(index)
