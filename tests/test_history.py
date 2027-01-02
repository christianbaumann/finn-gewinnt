"""Werte je Spieler über gespeicherte Spiele und die Endpunkte des Verlaufs."""

import json

import pytest
from fastapi.testclient import TestClient

from finn_gewinnt.domain.board import SECTOR_DEGREES, SECTORS, polar
from finn_gewinnt.domain.history import RECENT_GAMES, history, player_names
from finn_gewinnt.domain.turn import Confidence, Dart
from finn_gewinnt.domain.x01 import X01
from finn_gewinnt.game_storage import GameStorage, Status
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession


def dart(number, radius):
    point = polar(radius, SECTORS.index(number) * SECTOR_DEGREES)
    return Dart(point, 3, Confidence.SURE)


T20, T19, D12 = dart(20, 102), dart(19, 102), dart(12, 165)
S12 = dart(12, 135)
MAXIMUM, MISS = (T20,) * 3, (Dart(),)
NINE = (T20, T19, D12)  # Finish von 141


def won_by_anna(*others):
    """Anna macht mit 9 Darts aus, jeder andere wirft je Aufnahme daneben."""
    misses = (MISS,) * len(others)
    turns = (MAXIMUM, *misses, MAXIMUM, *misses, NINE)
    return X01(("Anna", *others), 1, turns=turns)


@pytest.fixture
def store(tmp_path):
    return GameStorage(tmp_path)


def name(number):
    return f"20260101-12{number:04d}-000000"


def save(store, number, game, status=Status.FINISHED):
    store.save_game(name(number), game, status)


def of(store, player):
    return history(player, store.finished_games())


def test_values_of_501_over_all_games(store):
    save(store, 1, won_by_anna("Ben"))
    # Ben beginnt und macht aus, Anna steht auf Doppel
    save(store, 2, X01(("Ben", "Anna"), 1, turns=(MAXIMUM, MAXIMUM, MAXIMUM, MAXIMUM, NINE)))

    (anna,) = of(store, "Anna")
    (ben,) = of(store, "Ben")

    assert (anna.type, anna.games, anna.wins, anna.win_rate) == ("x01", 2, 1, 0.5)
    assert anna.values == {
        "average": pytest.approx((501 + 360) / (9 + 6) * 3),
        "highest_finish": 141,
        "double_rate": 1.0,
    }
    assert (ben.wins, ben.values["highest_finish"]) == (1, 141)
    assert [entry.winner for entry in anna.recent] == ["Ben", "Anna"]
    assert anna.recent[0].date.isoformat() == "2026-01-01T12:00:02"


def test_missed_doubles_count_and_single_out_does_not(store):
    # Rest 24: S12 verfehlt D12, D12 macht aus
    turns = (MAXIMUM, MAXIMUM, (T20, T19, Dart()), (S12, D12))
    save(store, 1, X01(("Anna",), 1, turns=turns))
    rate = of(store, "Anna")[0].values["double_rate"]
    assert rate is not None and rate < 1.0

    save(store, 1, X01(("Anna",), 1, turns=turns, single_out={"Anna"}))
    assert of(store, "Anna")[0].values["double_rate"] is None


def test_games_alone_count_as_games_but_not_as_wins(store):
    save(store, 1, won_by_anna())

    (anna,) = of(store, "Anna")

    assert (anna.games, anna.wins, anna.win_rate) == (1, 0, None)


def test_only_finished_games_count(store):
    save(store, 1, won_by_anna("Ben"))
    save(store, 2, X01(("Anna", "Caro"), 1), Status.RUNNING)
    save(store, 3, X01(("Anna", "Dora"), 1), Status.ABORTED)
    (store.folder / "games" / "kaputt.json").write_text("{", encoding="utf-8")

    assert of(store, "Anna")[0].games == 1
    assert player_names(store.finished_games()) == ["Anna", "Ben"]


def test_old_file_without_type_appears(store):
    save(store, 1, won_by_anna("Ben"))
    path = store.folder / "games" / f"{name(1)}.json"
    content = json.loads(path.read_text(encoding="utf-8"))
    del content["type"], content["confirmed"]
    path.write_text(json.dumps(content), encoding="utf-8")

    assert of(store, "Anna")[0].type == "x01"


def test_recent_games_are_limited_but_values_cover_all(store):
    for number in range(RECENT_GAMES + 2):
        save(store, number, won_by_anna("Ben"))

    (anna,) = of(store, "Anna")

    assert (anna.games, anna.wins) == (RECENT_GAMES + 2, RECENT_GAMES + 2)
    assert len(anna.recent) == RECENT_GAMES
    assert anna.recent[0].id == name(RECENT_GAMES + 1)


def client_for(store, tmp_path):
    session = LiveSession(None, {}, tmp_path / "turns", {}, store=store)
    return TestClient(create_live_app(session), base_url="http://localhost")


def query(client, player):
    return client.get("/api/history", params={"player": player})


def test_deleted_game_is_gone_for_every_player(store, tmp_path):
    save(store, 1, won_by_anna("Ben"))
    save(store, 2, won_by_anna("Ben"))
    client = client_for(store, tmp_path)

    assert client.delete(f"/api/history/{name(2)}").status_code == 200

    for player in ("Anna", "Ben"):
        (entry,) = query(client, player).json()["types"]
        assert (entry["games"], [game["id"] for game in entry["recent"]]) == (1, [name(1)])
    assert client.delete(f"/api/history/{name(2)}").status_code == 404
    client.delete(f"/api/history/{name(1)}")
    assert query(client, "Anna").json()["types"] == []
    assert client.get("/api/history").json() == {"players": []}


def test_shown_game_cannot_be_deleted(store, tmp_path):
    client = client_for(store, tmp_path)
    client.post("/api/game", json={"players": ["Anna"], "legs_to_win": 1})
    (path,) = (store.folder / "games").iterdir()

    response = client.delete(f"/api/history/{path.stem}")

    assert response.status_code == 409
    assert path.exists()


@pytest.mark.parametrize("status", [Status.RUNNING, Status.ABORTED])
def test_unfinished_game_cannot_be_deleted(store, tmp_path, status):
    client = client_for(store, tmp_path)
    # Erst nach der Sitzung gespeichert: sie zeigt das Spiel nicht
    save(store, 1, won_by_anna("Ben"), status)

    assert client.delete(f"/api/history/{name(1)}").status_code == 404
    assert (store.folder / "games" / f"{name(1)}.json").exists()


@pytest.mark.parametrize("game", ["..%2Fplayers", "%2E%2E%5Cplayers", "players", "..", "*"])
def test_only_games_can_be_deleted(store, tmp_path, game):
    store.add_player("Anna")
    save(store, 1, won_by_anna("Ben"))

    response = client_for(store, tmp_path).delete(f"/api/history/{game}")

    assert response.status_code in (404, 405)
    assert store.players() == ["Anna"]
    assert len(store.finished_games()) == 1


@pytest.mark.parametrize("player", [" ", ".."])
def test_unusable_player_is_rejected(store, tmp_path, player):
    assert query(client_for(store, tmp_path), player).status_code == 422


def test_simulation_has_its_own_history(store, tmp_path):
    save(store, 1, won_by_anna("Ben"))
    simulation = GameStorage(tmp_path / "simulation")

    assert client_for(simulation, tmp_path).get("/api/history").json() == {"players": []}
