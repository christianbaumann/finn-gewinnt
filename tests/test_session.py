import pytest
from fastapi.testclient import TestClient
from sequence import Clock, calibrations, throw

from finn_gewinnt.cameras.source import CameraReadError
from finn_gewinnt.web import session as session_module
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession


class Source:
    def __init__(self):
        self.clock, self.queue = Clock(), []

    def read(self):
        return self.queue.pop(0)


@pytest.fixture
def source():
    return Source()


@pytest.fixture
def session(source):
    return LiveSession(source, calibrations())


@pytest.fixture
def client(session):
    return TestClient(create_live_app(session), base_url="http://localhost")


def play(session, source, *images):
    for image_set in images:
        source.queue = list(source.clock.frames(image_set))
        while source.queue:
            session.step()


def test_shows_turn_and_starts_next_after_pull(client, session, source):
    assert client.get("/api/frames/cam1.jpg").status_code == 404

    play(session, source, *(throw(n, "before") for n in (1, 2, 3)), throw(3, "after"))
    state = client.get("/api/state").json()

    assert [d["field"] for d in state["darts"]] == ["D20", "D6", "D3"]
    assert state["total"] == 58
    assert client.get("/api/frames/cam1.jpg").status_code == 200

    play(session, source, throw(1, "before"))
    state = client.get("/api/state").json()

    assert state == {**state, "turn": 2, "total": 0, "darts": []}


def test_next_button_starts_new_turn(client, session, source):
    play(session, source, throw(1, "before"), throw(1, "after"))

    state = client.post("/api/next", json={}).json()

    assert (state["turn"], state["darts"]) == (2, [])
    assert client.post("/api/next").status_code == 422


def test_camera_failure_is_shown(session, monkeypatch):
    def fail():
        session._stopped.set()
        raise CameraReadError("cam1 liefert keine Bilder mehr.")

    monkeypatch.setattr(session, "step", fail)
    monkeypatch.setattr(session_module, "RETRY_S", 0)
    session.start()
    session.stop()

    assert session.snapshot()["error"] == "cam1 liefert keine Bilder mehr."


def test_serves_live_page(client):
    assert "Nächste Aufnahme" in client.get("/").text
    assert client.get("/api/board").json()["cameras"] == ["cam1", "cam2", "cam3"]
