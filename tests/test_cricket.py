import pytest

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar
from finn_gewinnt.domain.cricket import Cricket
from finn_gewinnt.domain.games import create
from finn_gewinnt.domain.match import OptionsError
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.web.games import cricket as view

RADII = {"S": 135, "D": 165, "T": 102}


def dart(field):
    """ "T20", "D5", "S7", "25", "BULL" oder "0"."""
    if field == "0":
        return Dart(BoardPoint(0, 200))
    if field in ("25", "BULL"):
        return Dart(BoardPoint(0, 0 if field == "BULL" else 11))
    angle = SECTORS.index(int(field[1:])) * SECTOR_DEGREES
    return Dart(polar(RADII[field[0]], angle))


def turn(*fields):
    return tuple(map(dart, fields))


def play(*turns, players=("Anna", "Ben"), legs=1, **options):
    game = Cricket(players, legs, **options)
    for fields in turns:
        game = game.finish_turn(turn(*fields))
    return game


def player(game, index=0, current=()):
    return game.standing(turn(*current)).players[index]


# Schließt alle Ziele von Cricket in drei Aufnahmen
CLOSE_ALL = (("T20", "T19", "T18"), ("T17", "T16", "T15"), ("BULL", "25", "0"))


@pytest.mark.parametrize(
    ("variant", "targets"),
    [
        ("cricket", (20, 19, 18, 17, 16, 15, 25)),
        ("tactics", (*range(20, 9, -1), 25)),
    ],
)
def test_fixed_targets(variant, targets):
    assert Cricket(("Anna",), 1, variant=variant).targets == targets


def test_random_targets_are_drawn_once_and_kept():
    game = create("cricket", ("Anna",), 1, {"variant": "random"})

    assert len(set(game.targets)) == 7
    assert set(game.targets) <= set(range(1, 21)) | {25}
    assert list(game.targets) == sorted(game.targets, key=lambda t: (t == 25, -t))
    assert create("cricket", ("Anna",), 1, game.options()) == game
    assert game.finish_turn(turn("0")).undo()[0].targets == game.targets


@pytest.mark.parametrize(
    "options",
    [
        {"variant": "golf"},
        {"scoring": True},
        {"targets": [20, 19]},
        {"variant": "random", "targets": [True, 2, 3, 4, 5, 6, 7]},
        {"variant": "random", "targets": [1, 1, 2, 3, 4, 5, 6]},
        {"variant": "random", "targets": "1234567"},
        {"turns": []},
    ],
)
def test_invalid_options_are_rejected(options):
    with pytest.raises(OptionsError):
        create("cricket", ("Anna",), 1, options)


@pytest.mark.parametrize(
    ("field", "index", "marks"),
    [("S20", 0, 1), ("D20", 0, 2), ("T20", 0, 3), ("25", 6, 1), ("BULL", 6, 2)],
)
def test_marks_of_a_dart(field, index, marks):
    assert player(play(), current=(field,)).marks[index] == marks


def test_overflow_of_one_dart_closes_and_scores():
    anna = player(play(), current=("D20", "T20"))

    assert (anna.marks[0], anna.points, anna.mpr) == (3, 40, 7.5)


@pytest.mark.parametrize(
    ("scoring", "points"),
    [("standard", (60, 0, 0)), ("cut_throat", (0, 0, 60)), ("no_score", (0, 0, 0))],
)
def test_excess_marks_by_scoring(scoring, points):
    # Ben hat die 20 zu, Carl nicht
    game = play(("T20",), ("T20",), ("0",), players=("Anna", "Ben", "Carl"), scoring=scoring)
    standing = game.standing(turn("T20"))

    assert tuple(p.points for p in standing.players) == points


def test_dead_and_other_targets_count_nothing():
    game = play(("T20",), ("T20",))
    standing = game.standing(turn("T20", "T14"))

    assert standing.current.marks == 0
    assert standing.players[0].points == 0


def test_all_closed_with_fewer_points_does_not_win():
    game = play(
        ("0",),
        ("T20", "T20"),
        CLOSE_ALL[0],
        ("0",),
        CLOSE_ALL[1],
        ("0",),
        CLOSE_ALL[2],
        ("0",),
    )
    # Anna hat die 20 erst nach Bens Punkten geschlossen
    anna, ben = game.standing().players
    assert (anna.marks, anna.points, ben.points) == ((3,) * 7, 0, 60)
    assert not game.standing().over


def test_winning_leg_previews_and_counts_with_the_pull():
    game = play(CLOSE_ALL[0], ("0",), CLOSE_ALL[1], ("0",), legs=2)

    preview = game.standing(turn("BULL", "25"))
    assert (preview.leg_winner, preview.over, preview.leg) == ("Anna", False, 1)

    standing = game.finish_turn(turn("BULL", "25")).standing()
    assert (standing.leg, standing.thrower, standing.leg_winner) == (2, "Ben", None)
    assert standing.players[0].legs == 1
    assert standing.players[0].marks == (0,) * 7


def test_cut_throat_winner_need_not_be_the_thrower():
    # Bens Punkte gehen an Anna und Carl, danach schließt Anna alles
    closing = [fields for closed in CLOSE_ALL for fields in (closed, ("0",), ("0",))]
    game = play(
        ("0",),
        ("T20", "T20"),
        ("0",),
        *closing[:-1],
        players=("Anna", "Ben", "Carl"),
        scoring="cut_throat",
    )
    assert [p.points for p in game.standing().players] == [60, 0, 60]
    assert not game.standing().over
    assert game.standing().thrower == "Carl"

    # Carls Punkte auf der 19 gehen an Ben
    standing = game.finish_turn(turn("T19", "T19", "T19")).standing()

    assert standing.winner == "Anna"


def test_first_in_start_order_wins_together():
    turns = [fields for closing in CLOSE_ALL for fields in (closing, closing)]
    game = play(*turns[:-1], scoring="no_score")

    assert game.standing().winner == "Anna"


def test_statistics_over_all_legs_and_ranking():
    leg = (CLOSE_ALL[0], ("T20",), CLOSE_ALL[1], ("0",), CLOSE_ALL[2])
    # Das zweite Leg beginnt Ben
    game = play(*leg, ("0",), *leg[:1], ("0",), *leg[2:3], ("0",), *leg[4:], legs=2)

    anna, ben = game.statistics()

    assert (anna.name, anna.legs, anna.best_turn, anna.points) == ("Anna", 2, 9, 0)
    assert anna.mpr == pytest.approx(7)
    assert (ben.best_turn, ben.marks) == (3, 3)


@pytest.mark.parametrize("scoring", ["standard", "cut_throat"])
def test_ranking_by_points(scoring):
    game = play(("T20", "T20"), ("0",), scoring=scoring)

    # Cut Throat: Anna hat die wenigsten
    assert game.statistics()[0].name == "Anna"


def names(old, new):
    return [call.name for call in view.announce(old, new)]


def test_calls_marks_after_the_third_dart_only():
    game = play()
    two, three = game.standing(turn("T20", "T19")), game.standing(turn("T20", "T19", "T18"))

    assert names(game.standing(), two) == []
    assert names(two, three) == ["marks-9"]
    assert names(game.standing(), game.standing(turn("0", "0", "0"))) == ["no-marks"]


@pytest.mark.parametrize(("legs", "call"), [(1, "match"), (2, "game-shot")])
def test_calls_game_shot_when_the_turn_gives_a_winner(legs, call):
    game = play(CLOSE_ALL[0], ("0",), CLOSE_ALL[1], ("0",), legs=legs)
    new = game.standing(turn("BULL", "25"))

    assert names(game.standing(turn("BULL")), new) == [call]
    assert names(new, game.standing(turn("BULL", "25", "0"))) == []
