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


def tied_game(tmp_path):
    session = make_session(None, tmp_path)
    client = client_for(session)
    start(client, "Anna", "Ben", mode="one_dart", order="down", bull=False)
    for _ in range(14):
        session.next_turn()
    return session, client


def choose(client, player):
    return client.post("/api/game/tiebreak", json={"player": player})


def test_tiebreak_survives_restart_and_undo_takes_the_choice_first(tmp_path):
    session, _ = tied_game(tmp_path)
    assert session.snapshot()["game"]["tie"] == ["Anna", "Ben"]

    restarted = make_session(None, tmp_path)
    client = client_for(restarted)
    state = restarted.snapshot()
    assert (state["game"]["tie"], state["game"]["thrower"]) == (["Anna", "Ben"], None)
    restarted.add(state["turn"], polar(DOUBLE, 0))  # zählt nicht
    restarted.next_turn()
    assert restarted.snapshot()["game"]["players"] == state["game"]["players"]
    assert choose(client, "Caro").status_code == 422

    restarted.add(restarted.snapshot()["turn"], polar(DOUBLE, 0))
    state = choose(client, "Ben").json()
    assert (state["game"]["winner"], state["darts"]) == ("Ben", [])
    assert state["calls"][-1]["file"] == "match.mp3"
    assert choose(client, "Ben").status_code == 422

    restarted.undo()
    assert restarted.snapshot()["game"]["tie"] == ["Anna", "Ben"]
    restarted.undo()
    assert restarted.snapshot()["game"]["tie"] == []
    assert restarted.snapshot()["game"]["thrower"] == "Ben"


def test_tiebreak_needs_a_game(tmp_path):
    assert choose(client_for(make_session(None, tmp_path)), "Anna").status_code == 409


@pytest.mark.parametrize("pulled_first", [False, True])
def test_tiebreak_darts_do_not_count_in_the_next_leg(tmp_path, pulled_first):
    source = Source()
    session = make_session(source, tmp_path)
    client = client_for(session)
    play(session, source, throw(1, "before"))
    body = {"mode": "one_dart", "order": "down", "bull": False}
    client.post(
        "/api/game",
        json={
            "type": "around_the_clock",
            "players": ["Anna", "Ben"],
            "legs_to_win": 2,
            "options": body,
        },
    )
    for _ in range(14):
        session.next_turn()
    play(session, source, throw(1, "after"))
    assert len(session.snapshot()["darts"]) == 1
    if pulled_first:
        play(session, source, throw(1, "before"))

    choose(client, "Ben")
    play(session, source, throw(1, "before"))

    state = session.snapshot()
    assert (state["game"]["leg"], state["game"]["thrower"], state["darts"]) == (2, "Ben", [])
    assert [player["darts"] for player in state["game"]["players"]] == [0, 0]


def test_history_names_the_winner_of_the_tiebreak(tmp_path):
    session, client = tied_game(tmp_path)
    choose(client, "Ben")

    (entry,) = client.get("/api/history", params={"player": "Anna"}).json()["types"]

    assert (entry["wins"], entry["recent"][0]["winner"]) == (0, "Ben")
