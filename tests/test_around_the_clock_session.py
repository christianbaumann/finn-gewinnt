import pytest
from fastapi.testclient import TestClient
from sequence import Clock, calibrations, throw

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

DOUBLE = 165


class Source:
    def __init__(self):
        self.clock, self.queue = Clock(), []

    def read(self):
        return self.queue.pop(0)


def make_session(source, tmp_path):
    ids = {name: f"id-{name}" for name in calibrations()}
    store = GameStorage(tmp_path)
    return LiveSession(source, calibrations(), tmp_path / "turns", ids, store=store)


def client_for(session):
    return TestClient(create_live_app(session), base_url="http://localhost")


def play(session, source, *images):
    for image_set in images:
        source.queue = list(source.clock.frames(image_set))
        while source.queue:
            session.step()


def start(client, *players, **options):
    body = {"type": "around_the_clock", "players": players, "legs_to_win": 1, "options": options}
    return client.post("/api/game", json=body)


def targets(state):
    return [player["target"] for player in state["game"]["players"]]


def test_recognized_darts_move_the_target_and_pulling_switches(tmp_path):
    source = Source()
    session = make_session(source, tmp_path)
    client = client_for(session)
    play(session, source, throw(1, "before"))
    assert start(client, "Anna", "Ben", order="down", bull=False).status_code == 200

    play(session, source, throw(1, "after"))
    assert targets(session.snapshot()) == ["D19", "D20"]

    play(session, source, throw(1, "before"))
    state = session.snapshot()

    assert state["game"]["thrower"] == "Ben"
    assert (state["game"]["players"][0]["hits"], state["game"]["players"][0]["darts"]) == (1, 3)
    assert [c["file"] for c in state["calls"]][-3:] == ["du-brauchst.mp3", "double.mp3", "20.mp3"]


@pytest.mark.parametrize("random", ["redraw", "shuffle"])
def test_restart_and_undo_keep_the_random_target(tmp_path, random):
    session = make_session(None, tmp_path)
    client = client_for(session)
    state = start(client, "Anna", "Ben", order="random", random=random, bull=False).json()
    number = int(targets(state)[0].removeprefix("D"))
    session.add(state["turn"], polar(DOUBLE, SECTORS.index(number) * SECTOR_DEGREES))
    session.next_turn()
    session.next_turn()
    after = session.snapshot()["game"]
    assert after["players"][0]["open"] == 19

    restarted = make_session(None, tmp_path)
    assert restarted.snapshot()["game"]["players"] == after["players"]

    restarted.undo()
    restarted.undo()
    restarted.next_turn()
    restarted.next_turn()
    assert restarted.snapshot()["game"]["players"] == after["players"]


def test_invalid_options_are_rejected(tmp_path):
    client = client_for(make_session(None, tmp_path))

    assert start(client, "Anna", mode="three").status_code == 422
    assert start(client, "Anna", turns=[]).status_code == 422
