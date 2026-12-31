import pytest
from test_game import NINE_DARTER, darts, play

from finn_gewinnt.domain.game import Game
from finn_gewinnt.domain.statistics import statistics

# Zwei Legs zu zweit, die Werte im Test sind von Hand gerechnet
LEG_1 = (  # Anna beginnt und gewinnt
    "T20 T20 T20",  # Anna 180, Rest 321
    "T20 T20 20",  # Ben 140, Rest 361
    "T20 T20 20",  # Anna 140, Rest 181
    "T20 20 20",  # Ben 100, Rest 261
    "T20 T20 T20",  # Anna überwirft, Rest 1
    "20 20 19",  # Ben 59, Rest 202
    "T20 T19 14",  # Anna 131, Rest 50
    "T20 T20 20",  # Ben 140, Rest 62
    "10 D20",  # Anna checkt 50: Darts bei Rest 50 und 40
)
LEG_2 = (  # Ben beginnt, Anna gewinnt
    "T20 T20 T20",  # Ben 180, Rest 321
    "T20 T20 T20",  # Anna 180, Rest 321
    "T20 T20 T20",  # Ben 180, Rest 141
    "T20 20 20",  # Anna 100, Rest 221
    "T20 T19 8",  # Ben 125, dritter Dart bei Rest 24
    "T20 T20 T20",  # Anna 180, Rest 41
    "D16",  # Ben überwirft bei Rest 16
    "1 D20",  # Anna checkt 41: nur der zweite Dart bei geradem Rest
)


def example() -> Game:
    return play(Game(("Anna", "Ben"), 2), *LEG_1, *LEG_2)


def by_name(game: Game) -> dict:
    return {player.name: player for player in statistics(game)}


def test_the_example_is_played_out():
    standing = example().standing()

    assert (standing.over, standing.winner) == (True, "Anna")


def test_averages_per_game_and_leg():
    anna, ben = statistics(example())

    assert anna.average == pytest.approx(1002 / 25 * 3)
    assert anna.leg_averages == pytest.approx((501 / 14 * 3, 501 / 11 * 3))
    assert ben.average == pytest.approx(924 / 24 * 3)
    assert ben.leg_averages == pytest.approx((439 / 12 * 3, 485 / 12 * 3))


def test_high_turns_count_in_one_class_only():
    anna, ben = statistics(example())

    assert (anna.highest_turn, anna.tons, anna.high_tons, anna.maximums) == (180, 2, 1, 3)
    assert (ben.highest_turn, ben.tons, ben.high_tons, ben.maximums) == (180, 2, 2, 2)


def test_highest_finish_is_the_rest_before_the_turn():
    anna, ben = statistics(example())

    assert (anna.highest_finish, ben.highest_finish) == (50, None)


def test_double_rate_counts_darts_at_a_double_also_when_bust():
    anna, ben = statistics(example())

    assert anna.double_rate == pytest.approx(2 / 3)
    assert ben.double_rate == 0  # Rest 24 und der Überwurf bei 16


@pytest.mark.parametrize(("turn", "rate"), [("T20 T20 T20", None), ("T20 T19 D12", 1)])
def test_without_a_dart_at_a_double_there_is_no_rate(turn, rate):
    game = play(Game(("Anna",), 1), "T20 T20 T20", "T20 T20 T20")

    (anna,) = statistics(game.finish_turn(darts(turn)))

    assert anna.double_rate == rate


def test_missing_darts_count_as_misses_at_a_double():
    # "T20 T20 9" lässt Rest 12 ohne Dart auf ein Double, die leere Aufnahme sind 3 Fehlwürfe
    turns = ("T20 T20 T20", "T20 T20 T20", "T20 T20 9", "", "D6")

    (anna,) = statistics(play(Game(("Anna",), 1), *turns))

    assert anna.double_rate == pytest.approx(1 / 4)


def test_new_game_has_empty_values():
    (anna,) = statistics(Game(("Anna",), 1))

    assert (anna.average, anna.highest_turn, anna.maximums) == (0, 0, 0)
    assert (anna.highest_finish, anna.double_rate) == (None, None)


def names(game: Game) -> list[str]:
    return [player.name for player in statistics(game)]


def test_ranking_follows_the_rest_at_equal_legs():
    maximum, finish = NINE_DARTER[0], NINE_DARTER[2]
    game = Game(("Ben", "Anna", "Caro"), 1)
    # Ben Rest 380, Caro Rest 320, Anna checkt
    turns = ("20 20 20", maximum, "T20 T20 T20", "20 20 20", maximum, "1", "1", finish)

    assert names(play(game, *turns)) == ["Anna", "Caro", "Ben"]


def test_ranking_puts_won_legs_before_the_rest():
    maximum, finish = NINE_DARTER[0], NINE_DARTER[2]
    game = Game(("Anna", "Ben", "Caro"), 2)
    first = (maximum, "1", "1", maximum, "1", "1", finish)
    second = (maximum, maximum, "1", maximum, "1", "1", finish)  # Ben beginnt und gewinnt
    third = (maximum, maximum, "1", "1", maximum, "1", "1", finish)  # Caro beginnt, Anna gewinnt
    result = play(game, *first, *second, *third)

    assert result.standing().over
    # Ben hat im letzten Leg mehr Rest als Caro, aber ein Leg gewonnen
    assert names(result) == ["Anna", "Ben", "Caro"]


def test_ranking_follows_the_finishes_when_played_on():
    maximum, finish = NINE_DARTER[0], NINE_DARTER[2]
    game = Game(("Anna", "Ben", "Caro"), 1, play_on=True)
    # Caro checkt zuerst, danach Anna
    turns = (maximum, "1", maximum, maximum, "1", maximum, "", "1", finish, finish)

    result = play(game, *turns)

    assert result.standing().over
    assert names(result) == ["Caro", "Anna", "Ben"]


def test_single_out_has_no_double_rate():
    game = Game(("Anna",), 1, single_out={"Anna"}).finish_turn(darts("T20 T20 T20"))

    assert statistics(game)[0].double_rate is None
