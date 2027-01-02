"""Start der Live-Anzeige mit umgesteckten Kameras, Neukalibrierung im laufenden Betrieb."""

import pytest
from fastapi.testclient import TestClient
from sequence import Clock, calibrations, throw

from finn_gewinnt import cli, storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.source import FrameSet, Renamed
from finn_gewinnt.domain.board import polar
from finn_gewinnt.domain.game import Game
from finn_gewinnt.vision.calibration import click_points
from finn_gewinnt.web import server
from finn_gewinnt.web.assign_app import create_assign_app
from finn_gewinnt.web.session import LiveSession

NAMES = ["cam1", "cam2", "cam3"]


@pytest.fixture
def data(tmp_path):
    """Gespeicherte Kalibrierung mit den IDs a, b, c."""
    folder = tmp_path / "calibration"
    ids = dict(zip(NAMES, "abc", strict=True))
    storage.save_calibration(folder, throw(1, "before"), ids, calibrations())
    return folder


def plug(monkeypatch, seen: dict[str, str]):
    """`seen`: welche unique ID welches Kamerabild liefert."""
    found = [live.CameraInfo(n, "Kamera", i, True) for n, i in enumerate(seen)]
    images = throw(1, "before")

    class Cameras:
        def __init__(self, indices):
            self.images = [images[seen[found[i].unique_id]] for i in indices]

        def read(self):
            return next(Clock().frames(dict(zip(NAMES, self.images, strict=True))))

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", Cameras)


@pytest.mark.parametrize(
    "seen",
    [
        {"a": "cam2", "b": "cam3", "c": "cam1"},  # Anschlüsse getauscht
        {"x": "cam3", "y": "cam1", "z": "cam2"},  # neue Anschlüsse
    ],
)
def test_live_assigns_replugged_cameras(seen, data, tmp_path, monkeypatch):
    plug(monkeypatch, seen)
    served = []
    monkeypatch.setattr(server, "serve_live", lambda *args: served.append(args))

    assert cli.main(["live", "--data", str(data), "--turns", str(tmp_path)]) == 0

    ((_, source, *_, store, camera_ids, _),) = served
    assert store.folder == cli.DATA_DIR
    assert camera_ids == {name: unique_id for unique_id, name in seen.items()}
    assert {n: i for n, (i, _) in storage.load_calibrations(data).items()} == camera_ids
    for frame in source.read().frames:
        assert (frame.image == throw(1, "before")[frame.camera]).all()


def test_unclear_cameras_are_chosen_by_hand(data, tmp_path, monkeypatch):
    plug(monkeypatch, {"a": "cam1", "b": "cam1", "c": "cam3"})
    served = []
    monkeypatch.setattr(server, "serve_live", lambda *args: served.append(args))
    choice = dict(zip(NAMES, ["cam2", "cam1", "cam3"], strict=True))
    monkeypatch.setattr(server, "choose_cameras", lambda *args: choice)

    assert cli.main(["live", "--data", str(data), "--turns", str(tmp_path)]) == 0

    assert served[0][7] == {"cam1": "b", "cam2": "a", "cam3": "c"}


def test_live_determines_the_code_state_at_start(data, tmp_path, monkeypatch):
    plug(monkeypatch, {"a": "cam1", "b": "cam2", "c": "cam3"})
    calls = []
    monkeypatch.setattr(cli, "app_info", lambda: calls.append("app_info"))
    monkeypatch.setattr(server, "serve_live", lambda *args: calls.append("serve"))

    assert cli.main(["live", "--data", str(data), "--turns", str(tmp_path)]) == 0

    assert calls == ["app_info", "serve"]


def test_assign_page_accepts_only_a_complete_choice():
    images = throw(1, "before")
    chosen = []
    client = TestClient(
        create_assign_app(images, images, chosen.append), base_url="http://localhost"
    )

    assert "zuordnen" in client.get("/").text
    assert client.get("/assign.js").status_code == 200
    assert client.get("/mode.js").status_code == 200
    assert client.get("/api/mode").json() == {"mode": "assign", "switches": []}
    assert client.get("/api/current/cam1.jpg").status_code == 200
    assert client.get("/api/other/cam1.jpg").status_code == 404
    twice = dict.fromkeys(NAMES, "cam1")
    assert client.post("/api/assign", json={"cameras": twice}).status_code == 400
    assert not chosen
    complete = dict(zip(NAMES, NAMES, strict=True))
    assert client.post("/api/assign", json={"cameras": complete}).status_code == 200
    assert chosen == [complete]


def test_recalibrating_one_camera_keeps_the_others(data, tmp_path):
    ids = dict(zip(NAMES, "abc", strict=True))
    images = throw(1, "before")

    class Source:
        def read(self):
            return next(Clock().frames(images))

    session = LiveSession(
        Source(), calibrations(), tmp_path / "turns", ids, storage.load_references(data)
    )
    session.step()
    client = TestClient(server.create_session_app(session, data), base_url="http://localhost")
    before = storage.load_calibrations(data)
    clicks = click_points(before["cam2"][1])

    assert [c["name"] for c in client.get("/kalibrierung/api/cameras").json()] == NAMES
    response = client.post("/kalibrierung/api/capture", json={"ids": ["b"]})
    assert response.json()["cameras"] == ["cam2"]
    assert client.post("/kalibrierung/api/calibrate/cam2", json={"points": clicks}).is_success
    # Unter `live` folgt nach dem Speichern kein neuer Server
    assert client.post("/kalibrierung/api/save", json={}).json()["continues"] is False
    assert client.get("/api/mode").json() == {"mode": "live", "switches": []}
    assert client.post("/api/mode", json={"mode": "simulation"}).status_code == 405

    after = storage.load_calibrations(data)
    assert [after[n][0] for n in NAMES] == ["a", "b", "c"]
    assert (after["cam1"][1].board_to_image == before["cam1"][1].board_to_image).all()
    assert client.get("/api/state").json()["moved"] == []


@pytest.fixture
def running_game(data, tmp_path):
    """Live-Anzeige mit gewerteter erster Aufnahme und einem Dart in der zweiten."""
    ids = dict(zip(NAMES, "abc", strict=True))
    images = throw(1, "before")

    class Source:
        def read(self):
            return next(Clock().frames(images))

    session = LiveSession(
        Source(), calibrations(), tmp_path / "turns", ids, storage.load_references(data)
    )
    session.step()
    session.start_game(Game(("Anna", "Ben"), 1))
    for _ in range(2):
        session.add(session.snapshot()["turn"], polar(102, 0))
        session.next_turn()
    session.add(session.snapshot()["turn"], polar(135, 0))
    client = TestClient(server.create_session_app(session, data), base_url="http://localhost")
    return client, session


def calibrate_all(client, data):
    saved = storage.load_calibrations(data)
    assert client.post("/kalibrierung/api/capture", json={"ids": list("abc")}).is_success
    for name in NAMES:
        clicks = click_points(saved[name][1])
        url = f"/kalibrierung/api/calibrate/{name}"
        assert client.post(url, json={"points": clicks}).is_success


def test_recalibrating_all_cameras_keeps_the_game(running_game, data):
    client, session = running_game
    before = session.snapshot()["game"]
    calibrate_all(client, data)

    assert client.post("/kalibrierung/api/save", json={}).is_success

    after = session.snapshot()
    assert after["darts"] == []  # beim Speichern gewertet
    assert [p["rest"] for p in after["game"]["players"]] == [p["rest"] for p in before["players"]]
    assert after["game"]["thrower"] == "Ben"
    assert [storage.load_calibrations(data)[n][0] for n in NAMES] == list("abc")


def test_leaving_without_saving_changes_nothing(running_game, data):
    client, session = running_game
    meta = (data / "meta.json").read_bytes()
    before = session.snapshot()

    calibrate_all(client, data)

    assert (data / "meta.json").read_bytes() == meta
    assert session.snapshot() == before


@pytest.mark.parametrize("ids", [[], ["a", "b"], ["a", "a", "a"]])
def test_recalibration_takes_one_or_all_cameras(running_game, ids):
    client, _ = running_game

    response = client.post("/kalibrierung/api/capture", json={"ids": ids})

    assert response.status_code == 400
    assert "1 oder 3" in response.json()["detail"]


def test_renamed_source_maps_names():
    frames = next(Clock().frames(throw(1, "before")))

    class Source:
        def read(self) -> FrameSet:
            return frames

    renamed = Renamed(Source(), {"cam1": "cam3", "cam2": "cam1", "cam3": "cam2"})

    assert [f.camera for f in renamed.read().frames] == ["cam3", "cam1", "cam2"]
