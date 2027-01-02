import pytest
from fastapi.testclient import TestClient

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession


def start(tmp_path):
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=GameStorage(tmp_path))
    return session, TestClient(create_live_app(session), base_url="http://localhost")


def throw(session, *numbers):
    for number in numbers:
        position = polar(102, SECTORS.index(number) * SECTOR_DEGREES)
        session.add(session.snapshot()["turn"], position)


def new_game(client, **options):
    body = {"type": "cricket", "players": ["Anna", "Ben"], "legs_to_win": 1, "options": options}
    return client.post("/api/game", json=body)


def test_random_game_and_targets_survive_restart_and_undo(tmp_path):
    session, client = start(tmp_path)
    game = new_game(client, variant="random", scoring="cut_throat").json()["game"]
    target = game["targets"][0]
    throw(session, target, target)
    session.next_turn()

    session, client = start(tmp_path)
    restarted = client.get("/api/state").json()["game"]

    assert restarted["targets"] == game["targets"]
    assert restarted["players"][0]["marks"][0] == 3
    assert restarted["players"][1]["points"] == 3 * target
    assert restarted["thrower"] == "Ben"

    state = client.post("/api/game/undo", json={}).json()

    assert state["game"]["targets"] == game["targets"]
    # MPR der offenen Aufnahme zählt nur die geworfenen Darts
    for key in ("marks", "points"):
        assert [p[key] for p in state["game"]["players"]] == [p[key] for p in restarted["players"]]
    assert len(state["darts"]) == 2


def test_switches_from_501(tmp_path):
    _, client = start(tmp_path)
    client.post("/api/game", json={"players": ["Anna"], "legs_to_win": 1})

    assert new_game(client).json()["game"]["type"] == "cricket"


@pytest.mark.parametrize("options", [{"variant": "golf"}, {"turns": []}])
def test_invalid_options_are_refused(tmp_path, options):
    _, client = start(tmp_path)

    assert new_game(client, **options).status_code == 422
