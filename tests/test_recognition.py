"""Erkennung im eigenen Thread: Reihenfolge und Aktionen bei wartenden Aufträgen."""

import threading
import time

import pytest
from fastapi.testclient import TestClient
from sequence import Clock, calibrations, throw

from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.game import Game
from finn_gewinnt.vision.scene import DartsPulled, Scene, Shot, judge
from finn_gewinnt.web import session as session_module
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import FAILURE, LiveSession, UndoBlockedError

# Großzügig: greift nur im Fehlerfall, auch auf einem ausgelasteten Rechner
TIMEOUT_S = 120
FIELDS = ["D20", "D6", "D3"]
THREE_DARTS = tuple(throw(n, "before") for n in (1, 2, 3)) + (throw(3, "after"),)


class Source:
    def __init__(self):
        self.clock, self.queue = Clock(), []

    def read(self):
        return self.queue.pop(0)


class Gate:
    """Die Erkennung rechnet erst, wenn der Test sie lässt."""

    def __init__(self):
        self.permits, self.entered = threading.Semaphore(0), threading.Event()

    def __call__(self, shot, cameras):
        self.entered.set()
        assert self.permits.acquire(timeout=TIMEOUT_S)
        return judge(shot, cameras)

    def open(self, count=100):
        self.permits.release(count)


@pytest.fixture
def gate(monkeypatch):
    gate = Gate()
    monkeypatch.setattr(session_module, "judge", gate)
    return gate


@pytest.fixture
def source():
    return Source()


@pytest.fixture
def session(source, tmp_path, gate):
    """Nur der Erkennungs-Thread läuft, die Bilder gibt der Test mit `show`."""
    ids = {name: f"id-{name}" for name in calibrations()}
    session = LiveSession(source, calibrations(), tmp_path / "turns", ids)
    session._jobs.start()
    yield session
    gate.open()
    session._jobs.stop()


def show(session, source, *images):
    for image_set in images:
        source.queue = list(source.clock.frames(image_set))
        while source.queue:
            session.step()


def wait_until(condition):
    deadline = time.monotonic() + TIMEOUT_S
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.005)


def finish(session, gate):
    gate.open()
    wait_until(lambda: not session._jobs.pending)
    return session.snapshot()


def fields(state):
    return [dart["field"] for dart in state["darts"]]


def in_background(action):
    thread = threading.Thread(target=action, daemon=True)
    thread.start()
    return thread


def test_darts_during_a_recognition_are_counted_in_order(session, source, gate):
    show(session, source, *THREE_DARTS)
    waiting = session.snapshot()
    assert (waiting["phase"], waiting["darts"]) == ("rechnet", [])

    state = finish(session, gate)

    assert (fields(state), state["phase"]) == (FIELDS, "ruhig")


def test_pull_ends_the_turn_only_after_the_last_result(session, source, gate):
    session.start_game(Game(("Anna", "Ben"), 1))
    show(session, source, *THREE_DARTS, throw(1, "before"))
    turn = session.snapshot()["turn"]

    gate.open(2)
    wait_until(lambda: len(session.snapshot()["darts"]) == 2)
    assert session.snapshot()["turn"] == turn
    state = finish(session, gate)

    assert (state["turn"], state["darts"]) == (turn + 1, [])
    assert state["game"]["players"][0]["last_turn"] == 58


def test_change_without_axis_and_pull_do_not_end_the_turn(session, source, gate, monkeypatch):
    monkeypatch.setattr("finn_gewinnt.vision.scene.find_dart_axis", lambda *args: None)
    show(session, source, throw(1, "before"), throw(1, "after"), throw(1, "before"))

    state = finish(session, gate)

    assert (state["turn"], state["darts"]) == (1, [])


def test_late_result_leaves_the_emptied_board_free(gate):
    scene, clock = Scene(calibrations()), Clock()

    def events(*images):
        return [e for i in images for f in clock.frames(i) if (e := scene.update(f))]

    shot, pulled = events(throw(1, "before"), throw(1, "after"), throw(1, "before"))
    assert isinstance(shot, Shot) and isinstance(pulled, DartsPulled)
    shot.occupancy.resolve(True)

    assert pulled.occupancy.dart
    assert not scene._occupied


def test_next_turn_waits_for_the_darts_before_it(session, source, gate):
    session.start_game(Game(("Anna", "Ben"), 1))
    show(session, source, throw(1, "before"), throw(1, "after"))

    click = in_background(session.next_turn)
    click.join(0.1)
    assert click.is_alive()
    gate.open()
    click.join(TIMEOUT_S)

    state = session.snapshot()
    assert (state["game"]["thrower"], state["darts"]) == ("Ben", [])
    assert state["game"]["players"][0]["last_turn"] == 40


def test_next_turn_after_a_waiting_pull_does_not_score_the_next_player(session, source, gate):
    session.start_game(Game(("Anna", "Ben"), 1))
    show(session, source, throw(1, "before"), throw(1, "after"), throw(1, "before"))

    click = in_background(session.next_turn)
    wait_until(lambda: len(session._jobs._jobs) == 3)
    gate.open()
    click.join(TIMEOUT_S)

    game = session.snapshot()["game"]
    assert (game["thrower"], game["players"][1]["last_turn"]) == ("Ben", None)


@pytest.mark.parametrize(
    "discard",
    [
        lambda session: session.start_game(Game(("Anna",), 1)),
        lambda session: session.recalibrate(calibrations(), {}),
    ],
    ids=["neues Spiel", "Neukalibrieren"],
)
def test_results_from_before_are_discarded(session, source, gate, discard):
    show(session, source, *THREE_DARTS)
    click = in_background(session.next_turn)
    wait_until(lambda: len(session._jobs._jobs) == 4)
    assert gate.entered.wait(TIMEOUT_S)

    discard(session)
    click.join(TIMEOUT_S)
    assert not click.is_alive()
    turn = session.snapshot()["turn"]
    gate.open()
    session._jobs.stop()  # wartet auf das laufende Ergebnis

    state = session.snapshot()
    assert (state["turn"], state["darts"], state["phase"] != "rechnet") == (turn, [], True)


def test_undo_is_blocked_while_darts_wait(session, source, gate):
    session.start_game(Game(("Anna", "Ben"), 1))
    session.next_turn()
    show(session, source, throw(1, "before"), throw(1, "after"))

    assert not session.snapshot()["game"]["undoable"]
    with pytest.raises(UndoBlockedError):
        session.undo()


def test_hand_hit_counts_at_once_and_a_full_turn_ignores_late_darts(session, source, gate):
    show(session, source, throw(1, "before"), throw(1, "after"))

    for _ in range(3):
        session.add(session.snapshot()["turn"], BoardPoint(0, 0))
    assert fields(session.snapshot()) == ["BULL"] * 3

    assert fields(finish(session, gate)) == ["BULL"] * 3


def test_state_answers_while_computing(session, source, gate):
    client = TestClient(create_live_app(session), base_url="http://localhost")
    show(session, source, throw(1, "before"), throw(1, "after"))
    assert gate.entered.wait(TIMEOUT_S)

    assert client.get("/api/state").json()["phase"] == "rechnet"


def test_failed_recognition_is_shown_and_the_next_dart_counts(session, source, monkeypatch):
    def fail(shot, cameras):
        raise ValueError("kaputt")

    monkeypatch.setattr(session_module, "judge", fail)
    # Die Meldung darf nicht schon verfallen sein, bevor der Test sie liest
    monkeypatch.setattr(session_module, "RETRY_S", TIMEOUT_S)
    show(session, source, throw(1, "before"), throw(1, "after"))
    wait_until(lambda: not session._jobs.pending)
    assert session.snapshot()["error"] == FAILURE

    monkeypatch.setattr(session_module, "judge", judge)
    show(session, source, throw(2, "after"))
    wait_until(lambda: session.snapshot()["darts"])

    assert fields(session.snapshot()) == ["D6"]


def test_stop_ends_both_threads(tmp_path):
    class Still:
        clock = Clock()

        def read(self):
            time.sleep(0.01)
            return next(self.clock.frames(throw(1, "before")))

    session = LiveSession(Still(), calibrations(), tmp_path / "turns", {})
    session.start()

    session.stop()

    assert not session._thread.is_alive()
    assert not session._jobs._thread.is_alive()
