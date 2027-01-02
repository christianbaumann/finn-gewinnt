import json
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sequence import calibrations

from finn_gewinnt import game_storage
from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, BoardPoint, polar
from finn_gewinnt.domain.match import (
    DuplicatePlayerError,
    EmptyNameError,
    ReservedNameError,
)
from finn_gewinnt.domain.turn import Confidence, Correction, Dart
from finn_gewinnt.domain.x01 import X01
from finn_gewinnt.game_storage import GameStorage, Status
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

NAMES = ("Jörg", "Zoë <b>&", "A/B?#")
DARTS = (
    Dart(BoardPoint(1.25, 100.0625), 3, Confidence.SURE),
    Dart(BoardPoint(5.0, 5.0), 2, Confidence.CLOSE, Correction(BoardPoint(0.0, 0.0))),
    Dart(correction=Correction(), by_hand=True),
)


@pytest.fixture
def store(tmp_path):
    return GameStorage(tmp_path)


def files(store):
    return sorted((store.folder / "games").iterdir())


def statuses(store):
    return [json.loads(path.read_text(encoding="utf-8"))["status"] for path in files(store)]


def test_saved_game_is_loaded_unchanged(store):
    game = X01(NAMES, 3, turns=(DARTS, (), (Dart(),)))
    store.save_game("20260101-120000", game, Status.RUNNING)

    assert GameStorage(store.folder).load_running_game() == ("20260101-120000", game, {})
    saved = json.loads(files(store)[0].read_text(encoding="utf-8"))
    assert saved["status"] == "läuft"
    assert [dart["field"] for dart in saved["turns"][0]] == ["T20", "BULL", "0"]


@pytest.mark.parametrize("status", [Status.FINISHED, Status.ABORTED])
def test_ended_game_is_not_loaded_again(store, status):
    store.save_game("1", X01(("Anna",), 1), Status.RUNNING)
    store.save_game("2", X01(("Ben",), 1), status)

    assert store.load_running_game() is None


@pytest.mark.parametrize(
    "content",
    [
        b"{",
        b"\xff",
        b"[]",
        {"status": "läuft", "players": [1]},
        {"status": "läuft", "players": []},
        {"status": "läuft", "players": ["Ben"], "type": "halma"},
        {"status": "läuft", "players": ["Ben"], "type": []},
        {"status": "läuft", "players": ["Ben"], "single_out": 1},
    ],
)
def test_unreadable_game_is_reported_and_skipped(store, caplog, content):
    store.save_game("1", X01(("Anna",), 1), Status.RUNNING)
    if isinstance(content, dict):
        settings = {"legs_to_win": 1, "play_on": False, "turns": []}
        content = json.dumps(settings | content).encode()
    (store.folder / "games" / "2.json").write_bytes(content)

    assert store.load_running_game() == ("1", X01(("Anna",), 1), {})
    assert "2.json" in caplog.text


def test_failed_write_keeps_the_old_file(store, monkeypatch):
    store.save_game("1", X01(("Anna",), 1), Status.RUNNING)

    def fail(*args):
        raise OSError("Platte voll")

    monkeypatch.setattr(Path, "replace", fail)

    with pytest.raises(RecordingError, match="Platte voll"):
        store.save_game("1", X01(("Ben",), 1), Status.RUNNING)
    assert store.load_running_game()[1].players == ("Anna",)


@pytest.mark.parametrize("name", [".", ".."])
def test_game_rejects_names_that_cannot_be_removed(name):
    with pytest.raises(ReservedNameError):
        X01((name,), 1)


def test_new_game_never_takes_the_name_of_a_saved_one(store, monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls):
            return cls(2026, 1, 1, 12, 0, 0)

    monkeypatch.setattr(game_storage, "datetime", Clock)
    names = []
    for player in ("Anna", "Ben", "Caro"):
        names.append(store.new_game_name())
        store.save_game(names[-1], X01((player,), 1), Status.RUNNING)

    assert len(files(store)) == 3
    assert names == sorted(names)
    assert store.load_running_game()[1].players == ("Caro",)


def test_players_are_kept(store):
    assert store.players() == []

    for name in ("Jörg", " Zoë <b>& "):
        store.add_player(name)

    assert GameStorage(store.folder).players() == ["Jörg", "Zoë <b>&"]
    assert store.remove_player("Jörg") == ["Zoë <b>&"]
    assert store.remove_player("Jörg") == ["Zoë <b>&"]


@pytest.mark.parametrize(
    ("name", "error"),
    [
        (" ", EmptyNameError),
        ("Anna ", DuplicatePlayerError),
        (".", ReservedNameError),
        (" .. ", ReservedNameError),
    ],
)
def test_unusable_players_are_rejected(store, name, error):
    store.add_player("Anna")

    with pytest.raises(error):
        store.add_player(name)
    assert store.players() == ["Anna"]


def test_unreadable_players_are_not_overwritten(store):
    path = store.folder / "players.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(RecordingError, match="players.json"):
        store.add_player("Anna")
    assert path.read_text(encoding="utf-8") == "{"


def session_for(store, tmp_path):
    ids = {name: f"id-{name}" for name in calibrations()}
    source = object()  # nie gelesen; ohne Quelle wäre es die Simulation ohne Bestätigen
    return LiveSession(source, calibrations(), tmp_path / "turns", ids, store=store)


def client_for(store, tmp_path):
    app = create_live_app(session_for(store, tmp_path))
    return TestClient(app, base_url="http://localhost")


def hit(number, radius):
    point = polar(radius, SECTORS.index(number) * SECTOR_DEGREES)
    return [point.x, point.y]


T20, T19, D12 = hit(20, 102), hit(19, 102), hit(12, 165)


def take(client, *positions):
    """Eine Aufnahme von Hand, gewertet mit "Nächste Aufnahme"."""
    for position in positions:
        turn = client.get("/api/state").json()["turn"]
        client.post("/api/darts", json={"turn": turn, "position": position})
    return client.post("/api/next", json={}).json()


def start(client, *players, legs=2):
    body = {"players": players, "legs_to_win": legs}
    return client.post("/api/game", json=body).json()


def test_game_continues_after_a_restart(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna", "Ben")
    for positions in ((T20,) * 3, (T19,), (T20,) * 3, (), (T20, T19, D12), (T20,)):
        before = take(client, *positions)["game"]
    assert (before["leg"], before["thrower"]) == (2, "Anna")

    state = client_for(store, tmp_path).get("/api/state").json()

    assert state["game"] == before
    assert (state["darts"], state["storage_error"]) == ([], None)
    assert len(files(store)) == 1


def test_turn_after_a_restart_updates_the_same_file(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna", "Ben")
    take(client, T20)
    (saved,) = files(store)

    take(client_for(store, tmp_path), T19)

    assert files(store) == [saved]
    turns = json.loads(saved.read_text(encoding="utf-8"))["turns"]
    assert [[dart["field"] for dart in darts] for darts in turns] == [["T20"], ["T19"]]


def test_new_game_continues_after_a_restart_before_the_first_turn(store, tmp_path):
    start(client_for(store, tmp_path), "Anna")

    assert client_for(store, tmp_path).get("/api/state").json()["game"]["thrower"] == "Anna"


def test_finished_game_is_kept_but_not_continued(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna", legs=1)
    for positions in ((T20,) * 3, (T20,) * 3, (T20, T19, D12)):
        state = take(client, *positions)
    assert state["game"]["over"]
    assert statuses(store) == ["fertig"]

    client.delete("/api/game")

    assert statuses(store) == ["fertig"]
    assert client_for(store, tmp_path).get("/api/state").json()["game"] is None


def test_undo_is_saved_and_reopens_a_finished_game(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna", legs=1)
    for positions in ((T20,) * 3, (T20,) * 3, (T20, T19, D12)):
        take(client, *positions)

    client.post("/api/game/undo", json={})

    assert statuses(store) == ["läuft"]
    state = client_for(store, tmp_path).get("/api/state").json()
    assert (state["game"]["players"][0]["rest"], state["darts"]) == (141, [])


def confirmed_turn_before_restart(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna", "Ben")
    turn = client.get("/api/state").json()["turn"]
    client.post("/api/darts", json={"turn": turn, "position": T20})
    client.post("/api/confirm", json={"turn": turn})
    take(client)
    (folder,) = (tmp_path / "turns").iterdir()
    return folder


def verified(folder):
    return json.loads((folder / "meta.json").read_text(encoding="utf-8"))["verified"]


def test_confirmed_turn_changed_after_a_restart_is_revoked(store, tmp_path):
    folder = confirmed_turn_before_restart(store, tmp_path)
    client = client_for(store, tmp_path)

    state = client.post("/api/game/undo", json={}).json()

    assert state["verified"]
    client.post("/api/darts/0", json={"turn": state["turn"], "position": T19})
    assert not verified(folder)


def test_game_saved_without_confirmed_turns_is_loaded(store, tmp_path):
    confirmed_turn_before_restart(store, tmp_path)
    (saved,) = files(store)
    content = json.loads(saved.read_text(encoding="utf-8"))
    del content["confirmed"]
    saved.write_text(json.dumps(content), encoding="utf-8")

    state = client_for(store, tmp_path).post("/api/game/undo", json={}).json()

    assert (state["darts"][0]["field"], state["verified"]) == ("T20", False)


def test_ended_and_replaced_games_are_marked_as_aborted(store, tmp_path):
    client = client_for(store, tmp_path)
    start(client, "Anna")
    start(client, "Ben")
    client.delete("/api/game")

    assert statuses(store) == ["abgebrochen", "abgebrochen"]
    assert client_for(store, tmp_path).get("/api/state").json()["game"] is None


def test_removing_a_player_keeps_saved_games(store, tmp_path):
    client = client_for(store, tmp_path)
    client.post("/api/players", json={"name": "Anna"})
    start(client, "Anna")
    saved = files(store)[0].read_bytes()

    client.delete("/api/players/Anna")

    assert files(store)[0].read_bytes() == saved


def test_write_error_is_reported_and_the_game_goes_on(store, tmp_path):
    (store.folder / "games").write_text("im Weg", encoding="utf-8")
    client = client_for(store, tmp_path)

    start(client, "Anna", "Ben")
    state = take(client, T20)

    assert "games" in state["storage_error"]
    assert state["game"]["thrower"] == "Ben"

    (store.folder / "games").unlink()

    assert take(client)["storage_error"] is None


def test_player_endpoints(store, tmp_path):
    client = client_for(store, tmp_path)
    for name in NAMES:
        assert client.post("/api/players", json={"name": name}).status_code == 200
    assert client.get("/api/players").json() == list(NAMES)

    for name, message in ((" ", "braucht einen Namen"), ("Jörg", "nur einmal")):
        response = client.post("/api/players", json={"name": name})
        assert response.status_code == 422
        assert message in response.json()["detail"]

    assert client.delete("/api/players/A%2FB%3F%23").json() == list(NAMES[:2])


def test_single_out_is_saved_and_older_games_play_double_out(store):
    game = X01(NAMES, 1, single_out={NAMES[0]})
    store.save_game("1", game, Status.RUNNING)

    assert GameStorage(store.folder).load_running_game()[1] == game

    content = json.loads(files(store)[0].read_text(encoding="utf-8"))
    del content["single_out"]
    files(store)[0].write_text(json.dumps(content), encoding="utf-8")

    assert GameStorage(store.folder).load_running_game()[1].single_out == frozenset()


# Wie vor dem Umbau geschrieben: ohne `type`
OLD_FILE = {
    "status": "läuft",
    "players": ["Anna", "Ben"],
    "legs_to_win": 1,
    "play_on": False,
    "single_out": ["Ben"],
    "turns": [
        [
            {
                "field": "T20",
                "position": [0.0, 102.0],
                "cameras": 3,
                "confidence": "sicher",
                "correction": None,
                "by_hand": False,
            }
        ]
    ],
    "confirmed": {},
}


def test_game_saved_without_a_type_is_501_and_goes_on(store, tmp_path):
    (store.folder / "games").mkdir()
    (store.folder / "games" / "1.json").write_text(json.dumps(OLD_FILE), encoding="utf-8")
    client = client_for(store, tmp_path)

    game = client.get("/api/state").json()["game"]
    assert (game["type"], game["thrower"], game["players"][0]["rest"]) == ("x01", "Ben", 441)

    take(client, T19)

    saved = json.loads(files(store)[0].read_text(encoding="utf-8"))
    assert (saved["type"], saved["single_out"], len(saved["turns"])) == ("x01", ["Ben"], 2)
