"""Welche Änderung am Spielstand wie angesagt wird."""

from pathlib import Path

from sequence import calibrations, throw
from test_session import Source, hit, play

from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.domain.x01 import X01
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web import calls
from finn_gewinnt.web.calls import KEPT_CALLS, camera_call
from finn_gewinnt.web.games.x01 import announce
from finn_gewinnt.web.session import LiveSession

T20, T7, D16 = hit(20, 102), hit(7, 102), hit(16, 165)
S20, S5, S1 = hit(20, 135), hit(5, 135), hit(1, 135)


def darts(*positions):
    return tuple(Dart(BoardPoint(*position)) for position in positions)


MAXIMUM = darts(T20, T20, T20)
SCORE_85 = darts(T20, S20, S5)
REST_141 = (MAXIMUM, MAXIMUM)


def game(*turns, players=("Anna",), legs=1):
    return X01(players, legs, turns=turns)


def said(old, new):
    return [(call.name, call.delay_ms) for call in announce(old, new)]


def thrown(play_so_far, before, after):
    """Ansagen, wenn sich die laufende Aufnahme ändert."""
    return said(play_so_far.standing(before), play_so_far.standing(after))


def pulled(play_so_far, turn):
    """Ansagen, wenn die laufende Aufnahme gewertet wird."""
    return said(play_so_far.standing(turn), play_so_far.finish_turn(turn).standing())


def test_third_dart_says_the_points():
    assert thrown(game(), (), SCORE_85[:1]) == []
    assert thrown(game(), SCORE_85[:1], SCORE_85[:2]) == []
    assert thrown(game(), SCORE_85[:2], SCORE_85) == [("85", 0)]


def test_three_darts_without_points_say_no_score():
    misses = (Dart(), Dart(), Dart())

    assert thrown(game(), misses[:2], misses) == [("no_score", 0)]


def test_pulling_says_no_points():
    assert pulled(game(), SCORE_85) == []
    assert pulled(game(), SCORE_85[:2]) == []


def test_bust_says_no_score_at_once():
    almost = game(*REST_141, darts(T20, S20, S20))  # Rest 41
    bust = darts(T20)

    assert thrown(almost, (), bust) == [("no_score", 0)]
    assert thrown(almost, bust, bust + darts(S1)) == []


def test_finish_says_game_shot_and_the_match_at_the_end():
    single = darts(S20, S1, S20)  # 41 ohne Double
    rest_41 = (*REST_141, darts(T20, S20, S20))
    checkout = darts(S1, hit(20, 165))  # 1 + D20

    assert thrown(game(*rest_41), single[:2], single) == [("no_score", 0)]
    assert thrown(game(*rest_41), checkout[:1], checkout) == [("match", 0)]
    assert thrown(game(*rest_41, legs=2), checkout[:1], checkout) == [("game-shot", 0)]


def test_change_says_the_rest_only_if_it_can_be_finished():
    assert pulled(game(*REST_141), darts(S20)) == [("du-brauchst", 2000), ("121", 0)]
    assert pulled(game(MAXIMUM), darts(T20, T20, D16)) == []  # 169
    assert pulled(game(MAXIMUM), darts(T20, T20, T7)) == []  # 180


def test_change_says_the_rest_of_the_next_thrower():
    two = game(MAXIMUM, (), MAXIMUM, players=("Anna", "Ben"))

    assert pulled(two, ()) == [("du-brauchst", 2000), ("141", 0)]


def test_correction_says_changed_points_again():
    assert thrown(game(), SCORE_85, darts(T20, S20, T20)) == [("140", 0)]
    assert thrown(game(), SCORE_85, darts(S20, T20, S5)) == []


def test_undone_turn_says_nothing():
    two = game(MAXIMUM, players=("Anna", "Ben"))
    before, reopened = two.undo()

    assert said(two.standing(), before.standing(reopened)) == []


def live(tmp_path, source=None):
    ids = {name: f"id-{name}" for name in calibrations()}
    return LiveSession(source, calibrations(), tmp_path / "turns", ids)


def enter(session, *positions):
    for position in positions:
        session.add(session.snapshot()["turn"], BoardPoint(*position))


def files(session):
    return [call["file"] for call in session.snapshot()["calls"]]


def test_state_numbers_the_calls(tmp_path):
    session = live(tmp_path)
    assert session.snapshot()["calls"] == []

    session.start_game(X01(("Anna",), 1))
    enter(session, T20, S20, S5)

    assert session.snapshot()["calls"] == [
        {"number": 1, "file": "game-on.mp3", "delay_ms": 0},
        {"number": 2, "file": "85.mp3", "delay_ms": 0},
    ]


def test_correction_removal_and_next_turn_are_announced(tmp_path):
    session = live(tmp_path)
    session.start_game(X01(("Anna",), 1))
    for _ in range(2):
        enter(session, T20, T20, T20)
        session.next_turn()
    turn = session.snapshot()["turn"]
    enter(session, T20, S20, S5)
    session.correct(turn, 2, BoardPoint(*S1))

    assert files(session)[-2:] == ["85.mp3", "81.mp3"]

    session.remove(turn, 2)
    session.next_turn()

    # 141 - 80 = 61
    assert files(session)[-3:] == ["81.mp3", "du-brauchst.mp3", "61.mp3"]


def test_without_a_game_nothing_is_announced(tmp_path):
    session = live(tmp_path)

    enter(session, T20, T20, T20)
    session.next_turn()

    assert files(session) == []


def test_only_the_last_calls_are_kept(tmp_path):
    session = live(tmp_path)
    session.start_game(X01(("Anna",), 1))
    turn = session.snapshot()["turn"]
    enter(session, T20, T20, S1)
    for count in range(KEPT_CALLS):
        session.correct(turn, 2, BoardPoint(*(S5 if count % 2 == 0 else S1)))

    state = session.snapshot()

    assert [call["number"] for call in state["calls"]] == list(range(3, KEPT_CALLS + 3))
    assert state["calls_last"] == KEPT_CALLS + 2


def rest_141(tmp_path):
    """Nach dem Wechsel steht die Ansage des Rests an."""
    session = live(tmp_path)
    session.start_game(X01(("Anna",), 1))
    for _ in range(2):
        enter(session, T20, T20, T20)
        session.next_turn()
    assert files(session)[-2:] == ["du-brauchst.mp3", "141.mp3"]
    return session


def test_next_change_drops_the_pending_rest(tmp_path):
    session = rest_141(tmp_path)

    enter(session, S1)

    assert files(session) == ["game-on.mp3", "180.mp3", "180.mp3"]
    assert session.snapshot()["calls_last"] == 5


def test_undo_drops_the_pending_rest_and_says_nothing(tmp_path):
    session = rest_141(tmp_path)

    session.undo()

    assert files(session) == ["game-on.mp3", "180.mp3", "180.mp3"]
    assert session.snapshot()["calls_last"] == 5


def test_a_resumed_game_says_nothing(tmp_path):
    store = GameStorage(tmp_path)
    ids = {name: name for name in calibrations()}
    before = LiveSession(Source(), calibrations(), tmp_path / "turns", ids, store=store)
    before.start_game(X01(("Anna",), 1))
    enter(before, T20, T20, T20)
    before.next_turn()
    source = Source()
    resumed = LiveSession(source, calibrations(), tmp_path / "turns", ids, store=store)

    play(resumed, source, throw(1, "before"))

    assert resumed.snapshot()["game"]["players"][0]["rest"] == 321
    assert files(resumed) == []


def test_ending_the_game_and_rematch_drop_all_calls(tmp_path):
    session = rest_141(tmp_path)

    session.end_game()

    assert files(session) == []
    assert session.snapshot()["calls_last"] == 5

    session.start_game(X01(("Anna",), 1))
    enter(session, T20, T20, T20)
    session.start_game(X01(("Anna",), 1))

    assert files(session) == ["game-on.mp3"]


def test_every_server_has_its_own_id(tmp_path):
    first, second = live(tmp_path), live(tmp_path)

    assert first.snapshot()["calls_id"] == first.snapshot()["calls_id"]
    assert first.snapshot()["calls_id"] != second.snapshot()["calls_id"]


def test_pulling_and_recalibration_announce_the_next_rest(tmp_path):
    source = Source()
    session = live(tmp_path, source)
    play(session, source, throw(1, "before"))
    session.start_game(X01(("Anna",), 1))
    for _ in range(2):
        enter(session, T20, T20, T20)
        session.next_turn()

    play(session, source, throw(1, "after"), throw(1, "before"))  # D20, Rest 101

    assert files(session)[-2:] == ["du-brauchst.mp3", "101.mp3"]

    enter(session, S1)
    session.recalibrate(calibrations(), {})

    assert files(session)[-1] == "100.mp3"


def test_single_out_announces_what_that_player_can_finish():
    before = X01(("Anna",), 1, single_out={"Anna"}, turns=(MAXIMUM,))
    after = before.finish_turn(darts(T20, T20, S20))  # Rest 181, 140 geworfen

    assert [name for name, _ in pulled(before, darts(T20, T20, S20))] == []
    assert after.standing().players[0].rest == 181
    one_more = after.finish_turn(darts(S1))  # Rest 180
    assert [name for name, _ in said(after.standing(), one_more.standing())] == [
        "du-brauchst",
        "180",
    ]


def test_every_camera_call_has_its_file():
    folder = Path(calls.__file__).parent / "static" / "ansagen"
    for name in calibrations():
        for state in ("black", "back"):
            assert (folder / camera_call(name, state).file).is_file()
