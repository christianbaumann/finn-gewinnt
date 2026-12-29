from finn_gewinnt.domain.board import polar
from finn_gewinnt.domain.turn import MAX_DARTS, Confidence, Dart, Turn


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
