import pytest

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.domain.match import (
    DuplicatePlayerError,
    EmptyNameError,
    GameOverError,
    LegsError,
    Match,
    NothingToUndoError,
    PlayerCountError,
)
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.domain.x01 import X01, PlayOnError, SingleOutError

# Radien mitten im Feld
RADII = {"S": 130, "T": 102, "D": 165}


def dart(label: str) -> Dart:
    if label == "BULL":
        return Dart(polar(0, 0))
    if label == "25":
        return Dart(polar(12, 0))
    ring, number = (label[0], label[1:]) if label[0] in "TD" else ("S", label)
    return Dart(polar(RADII[ring], SECTORS.index(int(number)) * SECTOR_DEGREES))


def darts(labels: str) -> tuple[Dart, ...]:
    return tuple(dart(label) for label in labels.split())


MAXIMUM = "T20 T20 T20"
NINE_DARTER = (MAXIMUM, MAXIMUM, "T20 T19 D12")
TO_32 = (MAXIMUM, MAXIMUM, "T20 9 D20")
TO_50 = (MAXIMUM, MAXIMUM, "T17 D20")


def play(game: X01, *turns: str) -> X01:
    for turn in turns:
        game = game.finish_turn(darts(turn))
    return game


def solo(*turns: str, legs: int = 2) -> X01:
    return play(X01(("Anna",), legs), *turns)


def duo(legs: int = 2) -> X01:
    return X01(("Anna", "Ben"), legs)


def test_helper_hits_the_named_fields():
    labels = "T20 D16 9 1 25 BULL"

    assert [d.score.label for d in darts(labels)] == labels.split()


def test_new_game_starts_at_501_with_the_first_player():
    standing = duo().standing()

    assert (standing.leg, standing.thrower, standing.over) == (1, "Anna", False)
    assert (standing.leg_winner, standing.winner, standing.finishes) == (None, None, ())
    assert (standing.bust, standing.finish, standing.turns) == (False, False, ())
    anna = standing.players[0]
    assert (anna.name, anna.rest, anna.legs, anna.last_turn) == ("Anna", 501, 0, None)
    assert (anna.darts_leg, anna.darts_game, anna.average_leg, anna.average_game) == (0, 0, 0, 0)


def test_turn_reduces_the_rest_and_passes_on():
    standing = play(duo(), "T20 20 5").standing()

    anna = standing.players[0]
    assert (standing.thrower, anna.rest, anna.last_turn, anna.darts_leg) == ("Ben", 416, 85, 3)
    assert anna.average_leg == anna.average_game == 85


@pytest.mark.parametrize(
    "turn", ["T20", "T10 1", "16 16"], ids=["unter 0", "Rest 1", "ohne Double"]
)
def test_bust_scores_nothing_and_counts_three_darts(turn):
    standing = solo(*TO_32, turn).standing()

    anna = standing.players[0]
    assert (anna.rest, anna.last_turn, anna.darts_leg) == (32, 0, 12)
    assert standing.turns[-1].bust
    assert not standing.turns[-1].finish


def test_outer_bull_is_no_double():
    standing = solo(MAXIMUM, MAXIMUM, "T20 T16 D4", "25").standing()

    assert standing.turns[-1].bust
    assert standing.players[0].rest == 25


def test_double_finishes_the_leg():
    standing = solo(*TO_32, "D16").standing()

    assert standing.turns[-1].finish
    assert (standing.leg, standing.players[0].legs) == (2, 1)
    assert standing.players[0].rest == 501


def test_bull_counts_as_double():
    assert solo(*TO_50, "BULL").standing().players[0].legs == 1


@pytest.mark.parametrize("turn", ["D16 T20 T20", "T20 D16"], ids=["Finish", "Überworfen"])
def test_darts_after_finish_or_bust_do_not_count(turn):
    result = solo(*TO_32, turn).standing().turns[-1]

    assert result.darts == darts(turn)[:1]
    assert result.rests == (32,)


@pytest.mark.parametrize("turn", ["", "20", "20 20"])
def test_missing_darts_count_as_misses(turn):
    standing = play(duo(), turn).standing()

    assert standing.thrower == "Ben"
    assert standing.players[0].darts_leg == 3


def test_finish_counts_only_the_thrown_darts():
    standing = solo(*TO_32, "16 D8").standing()

    assert standing.players[0].darts_game == 11
    assert standing.players[0].average_game == pytest.approx(501 / 11 * 3)


def test_unclear_dart_scores_nothing():
    standing = duo().finish_turn((Dart(),)).standing()

    assert standing.players[0].rest == 501


def test_turns_tell_counting_darts_and_rest_before_each():
    first, second = play(duo(), "T20 20 5", "1").standing().turns

    assert (first.player, first.leg, first.points, first.dart_count) == ("Anna", 1, 85, 3)
    assert (first.darts, first.rests) == (darts("T20 20 5"), (501, 441, 421))
    assert (second.player, second.rests) == ("Ben", (501,))


def test_current_darts_are_a_preview_without_passing_on():
    game = play(duo(), "T20", "1")

    standing = game.standing(darts("T19"))

    anna = standing.players[0]
    assert (standing.thrower, anna.rest, anna.last_turn) == ("Anna", 384, 60)
    assert (anna.darts_leg, anna.average_leg) == (4, pytest.approx(117 / 4 * 3))
    assert standing.current.rests == (441,)
    assert len(standing.turns) == 2


def test_preview_shows_bust():
    standing = solo(*TO_32).standing(darts("T20"))

    assert standing.bust
    assert (standing.players[0].rest, standing.players[0].darts_leg) == (32, 12)


def test_preview_shows_finish_without_starting_the_next_leg():
    standing = solo(*TO_32).standing(darts("D16"))

    assert standing.finish
    assert (standing.leg, standing.leg_winner, standing.over) == (1, "Anna", False)
    assert (standing.players[0].rest, standing.players[0].legs) == (0, 1)


def test_preview_of_the_last_finish_shows_the_winner():
    standing = solo(*TO_32, legs=1).standing(darts("D16"))

    assert (standing.winner, standing.over) == ("Anna", True)
    assert standing.thrower == "Anna"  # noch nicht gezogen


def test_last_needed_leg_ends_the_game():
    standing = solo(*NINE_DARTER, *NINE_DARTER).standing()

    assert (standing.over, standing.winner, standing.thrower) == (True, "Anna", None)
    assert (standing.leg, standing.leg_winner, standing.finishes) == (2, "Anna", ("Anna",))
    assert (standing.players[0].rest, standing.players[0].legs) == (0, 2)


def test_no_turn_after_the_game_is_over():
    game = solo(*NINE_DARTER, legs=1)

    with pytest.raises(GameOverError):
        game.finish_turn(darts("20"))
    assert game.standing(darts("20")) == game.standing()


def test_a_single_player_can_finish_a_game():
    assert solo(*NINE_DARTER, legs=1).standing().winner == "Anna"


def test_leg_averages_start_again_and_game_averages_continue():
    anna = solo(*NINE_DARTER, "T20 T20 T20").standing().players[0]

    assert (anna.darts_leg, anna.average_leg) == (3, 180)
    assert (anna.darts_game, anna.average_game) == (12, pytest.approx(681 / 12 * 3))


def test_start_moves_by_one_player_each_leg():
    game = X01(("Anna", "Ben", "Caro", "David"), 5)
    starters = []
    for _ in range(5):
        starter = game.standing().thrower
        starters.append(starter)
        # Der Anwerfende wirft einen Neun-Darter, alle anderen 0
        for turn in NINE_DARTER[:-1]:
            game = play(game, turn, "", "", "")
        game = play(game, NINE_DARTER[-1])

    assert starters == ["Anna", "Ben", "Caro", "David", "Anna"]


def test_play_on_skips_finished_players_and_ends_with_one_left():
    game = X01(("Anna", "Ben", "Caro"), 1, play_on=True)
    game = play(game, MAXIMUM, MAXIMUM, "", MAXIMUM, MAXIMUM, "", "T20 T19 D12")

    standing = game.standing()
    assert (standing.over, standing.leg_winner, standing.winner) == (False, "Anna", None)
    assert (standing.thrower, standing.finishes) == ("Ben", ("Anna",))

    game = play(game, "", "")
    assert game.standing().thrower == "Ben"  # Anna wird übersprungen

    standing = play(game, "T20 T19 D12").standing()
    assert (standing.over, standing.winner, standing.thrower) == (True, "Anna", None)
    assert standing.finishes == ("Anna", "Ben")
    assert [p.rest for p in standing.players] == [0, 0, 501]
    assert [p.legs for p in standing.players] == [1, 0, 0]


def test_play_on_skips_two_finished_players_in_a_row():
    game = X01(("Anna", "Ben", "Caro", "David"), 1, play_on=True)
    game = play(game, *(MAXIMUM, MAXIMUM, "", "") * 2, "T20 T19 D12", "T20 T19 D12")

    game = play(game, "", "")

    assert game.standing().thrower == "Caro"
    assert game.standing().finishes == ("Anna", "Ben")


def test_preview_of_a_finish_with_play_on_keeps_the_game_running():
    game = X01(("Anna", "Ben", "Caro"), 1, play_on=True)
    game = play(game, *(MAXIMUM, MAXIMUM, "") * 2)

    standing = game.standing(darts("T20 T19 D12"))

    assert (standing.finish, standing.over, standing.winner) == (True, False, None)
    assert (standing.thrower, standing.leg_winner) == ("Anna", "Anna")
    assert (standing.players[0].rest, standing.players[0].legs) == (0, 1)


def test_names_are_stored_without_surrounding_blanks():
    game = X01((" Anna", "Ben "), 1)

    assert game.players == ("Anna", "Ben")
    assert game.standing().thrower == "Anna"


@pytest.mark.parametrize("ending", [1, 2], ids=["Leg-Ende", "Spielende"])
def test_undo_restores_the_standing_before_leg_or_game_end(ending):
    before = solo(*NINE_DARTER * (ending - 1), *NINE_DARTER[:-1])
    after = play(before, "T20 T19 D12 1")

    undone, returned = after.undo()

    assert returned == darts("T20 T19 D12 1")
    assert undone == before
    assert undone.standing() == before.standing()


def test_undo_without_a_turn_is_rejected():
    with pytest.raises(NothingToUndoError):
        duo().undo()


@pytest.mark.parametrize(
    ("players", "legs", "play_on", "error"),
    [
        ((), 1, False, PlayerCountError),
        (("A", "B", "C", "D", "E"), 1, False, PlayerCountError),
        (("Anna", " "), 1, False, EmptyNameError),
        (("Anna", "Anna "), 1, False, DuplicatePlayerError),
        (("Anna",), 0, False, LegsError),
        (("A", "B", "C"), 2, True, PlayOnError),
        (("A", "B"), 1, True, PlayOnError),
    ],
)
def test_rejects_invalid_settings(players, legs, play_on, error):
    with pytest.raises(error):
        X01(players, legs, play_on=play_on)


@pytest.mark.parametrize(
    ("turns", "lead"),
    [((), 0), ((MAXIMUM,), -180), ((MAXIMUM, "T20"), 120)],
)
def test_lead_is_the_distance_to_the_best_opponent(turns, lead):
    assert play(duo(), *turns).standing().lead == lead


def test_lead_ignores_finished_players():
    game = play(
        X01(("A", "B", "C"), 1, play_on=True), MAXIMUM, "", "", MAXIMUM, "", "", "T20 T19 D12"
    )

    assert game.standing().lead == 0


def test_alone_there_is_no_lead():
    assert solo(MAXIMUM).standing().lead is None


def single_out(*turns: str) -> X01:
    return play(X01(("Anna",), 2, single_out={"Anna"}), *turns)


TO_71 = (MAXIMUM, MAXIMUM, "T20 T3 1")


def test_double_out_is_the_default_and_a_single_does_not_finish():
    standing = solo(*TO_71, "T20 1 10").standing()

    assert standing.players[0].double_out
    assert standing.players[0].rest == 71
    assert standing.turns[-1].bust


def test_single_out_finishes_on_any_field():
    standing = single_out(*TO_71, "T20 1 10").standing()

    assert standing.turns[-1].finish
    assert (standing.leg, standing.players[0].legs) == (2, 1)


def test_single_out_may_leave_a_rest_of_1():
    standing = single_out(*TO_71, "T20 10").standing()

    assert standing.players[0].rest == 1
    assert not standing.turns[-1].bust


def test_single_out_is_bust_below_zero():
    standing = single_out(*TO_71, "T20 T20").standing()

    assert standing.players[0].rest == 71
    assert standing.turns[-1].bust


def test_each_player_has_an_own_out_rule():
    game = play(X01(("Anna", "Ben"), 2, single_out={"Ben"}), MAXIMUM, MAXIMUM, MAXIMUM, MAXIMUM)
    standing = play(game, "T20 T3 1", "T20 T3 1", "T20 1 10", "T20 1 10").standing()

    anna, ben = standing.turns[-2:]
    assert (anna.player, anna.bust) == ("Anna", True)
    assert (ben.player, ben.finish) == ("Ben", True)


def test_single_out_only_for_players_of_the_game():
    with pytest.raises(SingleOutError):
        X01(("Anna",), 1, single_out={"Ben"})


# Spielarten ohne eigenes `from_options` reichen die Einstellungen an die Felder durch
def test_options_cannot_set_the_turns():
    from_options = Match.from_options.__func__

    with pytest.raises(TypeError):
        from_options(X01, ("Anna",), 1, {"turns": 1})
