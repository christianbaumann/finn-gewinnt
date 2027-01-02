import pytest

from finn_gewinnt.domain import board
from finn_gewinnt.domain.around_the_clock import BULL, AroundTheClock, statistics
from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar
from finn_gewinnt.domain.games import create
from finn_gewinnt.domain.match import NoTiebreakError, OptionsError, TiebreakError
from finn_gewinnt.domain.turn import Correction, Dart
from finn_gewinnt.web.games import around_the_clock as view

RADII = {
    "inner": 60,
    "outer": 135,
    "triple": (board.TRIPLE_INNER_RADIUS + board.TRIPLE_OUTER_RADIUS) / 2,
    "double": (board.DOUBLE_INNER_RADIUS + board.DOUBLE_OUTER_RADIUS) / 2,
}


def dart(number, ring="double"):
    return Dart(polar(RADII[ring], SECTORS.index(number) * SECTOR_DEGREES))


BULLSEYE = Dart(BoardPoint(0, 0))
OUTER_BULL = Dart(BoardPoint(10, 0))
MISS = Dart(BoardPoint(300, 300))


def make(*players, legs=1, **options):
    return AroundTheClock(players or ("Anna",), legs, **options)


def play(game, *turns):
    for turn in turns:
        game = game.finish_turn(turn)
    return game


def first(game, current=()):
    return game.standing(current).players[0]


def test_defaults():
    game = create("around_the_clock", ["Anna"], 1, {})

    assert {k: v for k, v in game.options().items() if k != "seed"} == {
        "field": "double",
        "mode": "until_hit",
        "order": "up",
        "random": "redraw",
        "bull": True,
        "tiebreaks": [],
    }
    assert game.targets() == (*range(1, 21), BULL)
    assert create("around_the_clock", ["Anna"], 1, game.options()) == game


@pytest.mark.parametrize(
    "options",
    [
        {"field": "treble"},
        {"mode": 1},
        {"order": []},
        {"random": "never"},
        {"bull": 1},
        {"seed": True},
        {"seed": "1"},
        {"turns": []},
        {"play_on": False},
        {"tiebreaks": 5},
        {"tiebreaks": [[1, "Zoe"]]},
        {"tiebreaks": [["1", "Anna"]]},
    ],
)
def test_rejects_invalid_options(options):
    with pytest.raises(OptionsError):
        create("around_the_clock", ["Anna"], 1, options)


@pytest.mark.parametrize(
    "order,start,end",
    [
        ("up", (1, 2, 3), (20, BULL)),
        ("down", (BULL, 20, 19), (2, 1)),
        ("clockwise", (1, 18, 4), (20, BULL)),
        ("counterclockwise", (5, 12, 9), (20, BULL)),
    ],
)
def test_orders(order, start, end):
    targets = make(order=order).targets()

    assert (targets[:3], targets[-2:], len(set(targets))) == (start, end, 21)


def test_without_bull_and_triple_never_has_it():
    assert make(bull=False, order="down").targets() == tuple(range(20, 0, -1))
    assert make(field="triple", order="down").targets() == tuple(range(20, 0, -1))


@pytest.mark.parametrize(
    "field,hits",
    [
        ("double", ["double"]),
        ("triple", ["triple"]),
        ("single", ["inner", "outer"]),
        ("inner", ["inner"]),
        ("outer", ["outer"]),
    ],
)
def test_fields(field, hits):
    game = make(field=field)

    for ring in RADII:
        assert first(game, [dart(1, ring)]).hits == (ring in hits), ring


@pytest.mark.parametrize("field", ["double", "single", "inner", "outer"])
def test_bull_counts_only_its_own_part(field):
    game = make(field=field, order="down")

    assert first(game, [BULLSEYE]).hits == (field == "double")
    assert first(game, [OUTER_BULL]).hits == (field != "double")


def test_corrected_and_added_darts_count_by_their_position():
    inner = dart(1, "inner").position
    corrected = Dart(dart(1, "outer").position, correction=Correction(inner))
    added = Dart(correction=Correction(inner), by_hand=True)
    bounce = Dart(inner, correction=Correction(None))

    for field, hits in (("inner", 2), ("outer", 0)):
        game = make(field=field, mode="need_3")  # das Ziel bleibt in der Aufnahme
        assert first(game, [corrected, added, bounce]).hits == hits


def test_until_hit_moves_at_once_and_only_on_the_current_target():
    player = first(make(), [dart(2), dart(1), dart(2)])

    assert (player.target, player.upcoming, player.open) == (3, (4, 5, 6), 19)
    assert (player.hits, player.darts) == (2, 3)


def test_darts_after_the_last_target_do_not_count():
    game = make(order="down", bull=False)
    game = play(game, *([dart(n), dart(n - 1), dart(n - 2)] for n in range(20, 2, -3)))

    standing = game.standing([dart(2), dart(1), MISS])

    assert (standing.over, standing.winner, standing.finish) == (True, "Anna", True)
    assert len(standing.current.darts) == 2
    assert (standing.players[0].darts, standing.players[0].legs) == (20, 1)


def test_missing_darts_are_misses_after_the_pull():
    game = make()

    assert first(game, [dart(1)]).darts == 1
    assert first(game.finish_turn([dart(1)])).darts == 3
    assert statistics(game.finish_turn([dart(1)]))[0].targets[1].darts == 2


@pytest.mark.parametrize("needed", [1, 2, 3])
def test_needed_hits_move_after_the_turn(needed):
    game = make(mode=f"need_{needed}")
    enough = [dart(1)] * needed

    assert first(game, enough).target == 1
    assert first(game.finish_turn(enough)).target == 2
    assert first(game.finish_turn(enough)).open == 20
    assert first(game.finish_turn(enough[:-1])).open == 21


def test_hits_do_not_add_up_across_turns():
    game = play(make(mode="need_2"), [dart(1)], [dart(2)])

    assert first(game).open == 21


def test_missed_target_comes_after_all_other_open_ones():
    game = make(mode="need_1", order="down", bull=False)
    game = play(game, [], *([dart(n)] for n in range(19, 2, -1)))

    assert (first(game).target, first(game).upcoming) == (2, (1, 20))
    game = play(game, [], [dart(1)])
    assert (first(game).target, first(game).upcoming) == (20, (2,))
    game = play(game, [dart(20)])
    assert (first(game).target, first(game).upcoming) == (2, ())
    assert play(game, [dart(2)]).standing().winner == "Anna"


def test_last_open_target_ends_the_leg_with_the_needed_hit():
    game = make(mode="need_2", order="down", bull=False)
    game = play(game, *([dart(n)] * 2 for n in range(20, 1, -1)))

    standing = game.standing([dart(1), dart(1), dart(1)])

    assert (standing.over, len(standing.current.darts)) == (True, 2)


def test_legs_alternate_the_starter():
    game = make("Anna", "Ben", legs=2, field="single", order="down", bull=False)
    finish = [
        [dart(n, "inner"), dart(n - 1, "inner"), dart(n - 2, "inner")] for n in range(20, 2, -3)
    ]
    turns = []
    for turn in finish:
        turns += [turn, []]
    game = play(game, *turns, [dart(2, "inner"), dart(1, "inner")])

    standing = game.standing()

    assert (standing.leg, standing.thrower, standing.over) == (2, "Ben", False)
    assert [(p.legs, p.target, p.darts) for p in standing.players] == [(1, 20, 0), (0, 20, 0)]
    assert game.undo()[0].standing().leg == 1


@pytest.mark.parametrize("random", ["redraw", "shuffle"])
def test_random_targets_are_the_same_after_restart_and_undo(random):
    game = create("around_the_clock", ["Anna"], 1, {"order": "random", "random": random, "seed": 7})
    for _ in range(5):
        game = game.finish_turn([dart(first(game).target)] if first(game).target != BULL else [])
    stored = create("around_the_clock", ["Anna"], 1, game.options())

    assert first(AroundTheClock(**{**vars(stored), "turns": game.turns})) == first(game)
    before, darts = game.undo()
    assert first(before.finish_turn(darts)) == first(game)
    assert bool(first(game).upcoming) == (random == "shuffle")


@pytest.mark.parametrize("random", ["redraw", "shuffle"])
def test_random_asks_every_open_target_once_before_a_missed_one(random):
    game = make(mode="need_1", order="random", random=random, seed=3)
    seen = []
    for _ in range(21):
        seen.append(first(game).target)
        game = game.finish_turn([])

    assert sorted(seen) == [*range(1, 21), BULL]
    assert first(game).target != seen[-1]
    assert seen != [*range(1, 21), BULL]


def test_statistics_rank_by_legs_open_targets_and_hits():
    game = play(make("Anna", "Ben", "Caro"), [dart(1)], [dart(1), dart(2)], [dart(1), MISS])

    ranking = statistics(game)

    assert [p.name for p in ranking] == ["Ben", "Anna", "Caro"]
    assert (ranking[0].hits, ranking[0].darts) == (2, 3)
    assert [(t.target, t.hits, t.darts) for t in ranking[0].targets[:3]] == [
        (1, 1, 1),
        (2, 1, 1),
        (3, 0, 1),
    ]
    assert view.result(game)["players"][0]["targets"][0]["target"] == "D1"


@pytest.mark.parametrize(
    "field,order,calls",
    [
        ("double", "up", ["du-brauchst", "double", "1"]),
        ("single", "up", ["du-brauchst", "1"]),
        ("outer", "up", ["du-brauchst", "outer", "1"]),
        ("double", "down", ["du-brauchst", "double", "bull"]),
        ("single", "down", ["du-brauchst", "bull"]),
        ("inner", "down", ["du-brauchst", "bull"]),
    ],
)
def test_announces_the_next_target_after_the_switch(field, order, calls):
    game = make("Anna", "Ben", field=field, order=order)

    spoken = view.announce(game.standing(), game.finish_turn([]).standing())

    assert [c.name for c in spoken] == calls
    assert spoken[0].delay_ms == 2000
    assert all(c.pending for c in spoken)
    assert view.announce(game.finish_turn([]).standing(), game.standing()) == ()


def test_announces_game_shot_with_the_finishing_dart():
    game = make(order="down", bull=False)
    game = play(game, *([dart(n), dart(n - 1), dart(n - 2)] for n in range(20, 2, -3)))

    spoken = view.announce(game.standing([dart(2)]), game.standing([dart(2), dart(1)]))

    assert [c.name for c in spoken] == ["match"]
    after = game.finish_turn([dart(2), dart(1)])
    assert view.announce(game.standing([dart(2), dart(1)]), after.standing()) == ()


def most_hits(*players, mode="one_dart", legs=1):
    return make(*players, legs=legs, mode=mode, order="down", bull=False)


def rounds(game, count, *first_turns):
    """`first_turns` und danach leere Aufnahmen, zusammen `count` je Spieler."""
    total = count * len(game.players)
    return play(game, *first_turns, *[[]] * (total - len(first_turns)))


def test_one_dart_moves_after_every_dart_and_fills_missing_ones():
    game = most_hits("Anna")

    preview = first(game, [MISS, dart(19)])
    assert (preview.target, preview.hits, preview.darts) == (18, 1, 2)
    player = first(game.finish_turn([MISS, dart(19)]))
    assert (player.target, player.hits, player.darts) == (17, 1, 3)


def test_three_darts_moves_after_the_turn():
    game = most_hits("Anna", mode="three_darts")

    assert first(game, [dart(20)] * 3).target == 20
    player = first(game.finish_turn([dart(20), dart(20)]))
    assert (player.target, player.hits, player.darts) == (19, 2, 3)


@pytest.mark.parametrize("mode,count", [("one_dart", 7), ("three_darts", 20)])
def test_most_hits_win_the_leg_after_all_targets(mode, count):
    game = rounds(most_hits("Anna", "Ben", mode=mode), count, [], [dart(20)])
    before = most_hits("Anna", "Ben", mode=mode)
    before = play(before, *game.turns[:-1])

    assert not before.standing([]).over
    assert not before.standing([dart(20)]).over  # erst mit dem Ziehen
    standing = game.standing()
    assert (standing.over, standing.winner, standing.tie) == (True, "Ben", ())
    assert [p.name for p in statistics(game)] == ["Ben", "Anna"]
    assert [c.name for c in view.announce(before.standing(), standing)] == ["match"]


def test_one_dart_last_turn_counts_only_the_remaining_targets():
    game = rounds(most_hits("Anna"), 6)

    standing = game.standing([MISS, dart(1), dart(1)])

    assert len(standing.current.darts) == 2
    assert statistics(game.finish_turn([]))[0].darts == 20


def test_tie_waits_for_the_choice():
    game = rounds(most_hits("Anna", "Ben", "Caro", legs=2), 7, [dart(20)], [dart(20)])
    standing = game.standing([dart(20)])

    assert (standing.tie, standing.thrower, standing.current) == (("Anna", "Ben"), None, None)
    assert (standing.leg, standing.over) == (1, False)
    with pytest.raises(TiebreakError):
        game.finish_turn([])
    with pytest.raises(TiebreakError, match="Caro"):
        game.choose_winner("Caro")

    chosen = game.choose_winner("Ben")
    standing = chosen.standing()
    assert (standing.leg, standing.thrower, standing.tie) == (2, "Ben", ())
    assert [p.legs for p in standing.players] == [0, 1, 0]
    assert create("around_the_clock", chosen.players, 2, chosen.options()).options() == (
        chosen.options()
    )
    with pytest.raises(NoTiebreakError):
        chosen.choose_winner("Ben")


def test_undo_takes_back_the_choice_first():
    game = rounds(most_hits("Anna", "Ben"), 7)
    chosen = game.choose_winner("Ben")

    assert chosen.standing().winner == "Ben"
    assert chosen.undo() == (game, ())
    assert game.undo()[0].standing().tie == ()


def test_announces_game_shot_with_the_choice():
    game = rounds(most_hits("Anna", "Ben", legs=2), 7)
    before = play(most_hits("Anna", "Ben", legs=2), *game.turns[:-1])

    assert view.announce(before.standing(), game.standing()) == ()
    spoken = view.announce(game.standing(), game.choose_winner("Anna").standing())
    assert [c.name for c in spoken] == ["game-shot", "du-brauchst", "double", "20"]
    assert view.announce(game.choose_winner("Anna").standing(), game.standing()) == ()
