import json
import re

import numpy as np
import pytest
from conftest import FIXTURE
from fastapi.testclient import TestClient

from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import polar
from finn_gewinnt.web import app as web_app
from finn_gewinnt.web.app import STATIC_DIR, create_app
from finn_gewinnt.web.assign_app import create_assign_app
from finn_gewinnt.web.cameras import ReplayCatalog
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.no_cameras_app import create_no_cameras_app
from finn_gewinnt.web.session import LiveSession

IDS = ["replay-cam1", "replay-cam2", "replay-cam3"]


@pytest.fixture
def client(tmp_path):
    app = create_app(ReplayCatalog(FIXTURE), tmp_path)
    return TestClient(app, base_url="http://localhost")


def test_select_calibrate_score_and_save(client, tmp_path, truth, calibrations):
    assert [c["id"] for c in client.get("/api/cameras").json()] == IDS
    assert client.get("/api/preview.jpg", params={"id": IDS[0]}).status_code == 200
    assert client.post("/api/capture", json={"ids": IDS}).json()["cameras"] == [
        "cam1",
        "cam2",
        "cam3",
    ]
    assert client.post("/api/save", json={}).status_code == 400

    for name in ("cam1", "cam2", "cam3"):
        response = client.post(f"/api/calibrate/{name}", json={"points": truth[name]["clicks"]})
        assert len(response.json()["labels"]) == len(board.SECTORS)

    centre = polar(60, 0)
    pixel = calibrations["cam1"].project(np.array([(centre.x, centre.y)]))[0]
    score = client.post("/api/score/cam1", json={"point": pixel.tolist()}).json()
    assert score == {"label": "20", "points": 20}
    assert client.post("/api/save", json={}).status_code == 200
    assert (tmp_path / "meta.json").exists()


def test_bad_clicks_are_explained_and_discard_calibration(client, truth):
    client.post("/api/capture", json={"ids": IDS})
    clicks = truth["cam1"]["clicks"]
    client.post("/api/calibrate/cam1", json={"points": clicks})

    response = client.post("/api/calibrate/cam1", json={"points": clicks[::-1]})

    assert response.status_code == 400
    assert "Uhrzeigersinn" in response.json()["detail"]
    assert client.post("/api/score/cam1", json={"point": clicks[0]}).status_code == 404


@pytest.mark.parametrize("ids", [IDS[:2], [IDS[0]] * 3, [*IDS[:2], "fremd"]])
def test_unusable_selection_is_reported(client, ids):
    assert client.post("/api/capture", json={"ids": ids}).status_code == 400


def test_calibration_alone_needs_all_cameras(client):
    response = client.post("/api/capture", json={"ids": IDS[:1]})

    assert response.status_code == 400
    assert "3 verschiedene" in response.json()["detail"]


def test_foreign_host_is_rejected(client):
    assert client.get("/api/cameras", headers={"host": "evil.example"}).status_code == 400


def test_serves_page(client):
    assert "Kalibrierung" in client.get("/").text


def test_calibration_of_replaced_image_is_discarded(client, truth, monkeypatch):
    client.post("/api/capture", json={"ids": IDS})
    calibrate = web_app.calibrate

    def capture_meanwhile(image, clicks):
        result = calibrate(image, clicks)
        client.post("/api/capture", json={"ids": IDS[::-1]})
        return result

    monkeypatch.setattr(web_app, "calibrate", capture_meanwhile)
    clicks = truth["cam1"]["clicks"]

    assert client.post("/api/calibrate/cam1", json={"points": clicks}).status_code == 409
    assert client.post("/api/score/cam1", json={"point": clicks[0]}).status_code == 404


def test_non_finite_point_is_rejected(client):
    response = client.post(
        "/api/score/cam1",
        content='{"point": [NaN, 1]}',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422


def test_save_needs_a_json_body(client):
    assert client.post("/api/save").status_code == 422


def test_capture_hints_click_points_of_saved_calibration(client, truth):
    assert client.post("/api/capture", json={"ids": IDS}).json()["hints"] == {}
    for name in ("cam1", "cam2", "cam3"):
        client.post(f"/api/calibrate/{name}", json={"points": truth[name]["clicks"]})
    client.post("/api/save", json={})

    hints = client.post("/api/capture", json={"ids": IDS[::-1]}).json()["hints"]

    # Die Hinweise folgen der Kamera, nicht ihrem Platz in der Auswahl
    for name, source in (("cam1", "cam3"), ("cam2", "cam2"), ("cam3", "cam1")):
        np.testing.assert_allclose(hints[name], truth[source]["clicks"], atol=20)


def test_capture_hints_survive_changed_camera_ids(client, tmp_path, truth):
    client.post("/api/capture", json={"ids": IDS})
    for name in ("cam1", "cam2", "cam3"):
        client.post(f"/api/calibrate/{name}", json={"points": truth[name]["clicks"]})
    client.post("/api/save", json={})
    # Nach dem Umstecken an andere Anschlüsse passt keine gespeicherte ID mehr
    storage.save_camera_ids(tmp_path, {name: f"alt-{name}" for name in truth if "cam" in name})

    hints = client.post("/api/capture", json={"ids": IDS}).json()["hints"]

    for name in ("cam1", "cam2", "cam3"):
        np.testing.assert_allclose(hints[name], truth[name]["clicks"], atol=20)


def test_single_camera_recalibration_gets_its_hints(client, tmp_path, truth):
    client.post("/api/capture", json={"ids": IDS})
    for name in ("cam1", "cam2", "cam3"):
        client.post(f"/api/calibrate/{name}", json={"points": truth[name]["clicks"]})
    client.post("/api/save", json={})
    app = create_app(ReplayCatalog(FIXTURE), tmp_path, counts=(1,))
    single = TestClient(app, base_url="http://localhost")

    hints = single.post("/api/capture", json={"ids": ["replay-cam2"]}).json()["hints"]

    # Die Wiedergabe nennt die einzeln aufgenommene Kamera cam1, es ist das Bild von cam2
    assert list(hints) == ["cam1"]
    np.testing.assert_allclose(hints["cam1"], truth["cam2"]["clicks"], atol=20)


@pytest.mark.parametrize("app", ["web", "live", "assign"])
def test_start_pages_are_not_cached(app, tmp_path):
    # Alle drei liegen unter derselben Adresse
    apps = {
        "web": lambda: create_app(ReplayCatalog(FIXTURE), tmp_path),
        "live": lambda: create_live_app(LiveSession(None, {}, tmp_path, {})),
        "assign": lambda: create_assign_app({}, {}, None),
    }
    client = TestClient(apps[app](), base_url="http://localhost")

    assert client.get("/").headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    ("app", "script"),
    [("web", "app.js"), ("live", "calls.js"), ("assign", "assign.js"), ("no_cameras", "mode.js")],
)
def test_scripts_are_revalidated(app, script, tmp_path):
    # Sonst läuft nach einem Update das alte Skript zur neuen Seite
    apps = {
        "web": lambda: create_app(ReplayCatalog(FIXTURE), tmp_path),
        "live": lambda: create_live_app(LiveSession(None, {}, tmp_path, {})),
        "assign": lambda: create_assign_app({}, {}, None),
        "no_cameras": lambda: create_no_cameras_app("", None, None),
    }
    client = TestClient(apps[app](), base_url="http://localhost")

    assert client.get(f"/{script}").headers["cache-control"] == "no-cache"


def test_every_listed_recording_is_served(tmp_path):
    # Ohne Bildquelle wie in der Simulation, die Spielseite der Kameras hat dieselben Dateien
    app = create_live_app(LiveSession(None, {}, tmp_path, {}))
    client = TestClient(app, base_url="http://localhost")
    script = client.get("/calls.js").text
    listed = json.loads(re.search(r"const CLIPS = (\[.*?\]);", script).group(1))

    assert sorted(listed) == sorted(
        path.name for path in (STATIC_DIR / "ansagen-echt").glob("*.mp3")
    )
    for name in listed:
        answer = client.get(f"/ansagen-echt/{name}")
        assert answer.headers["content-type"] == "audio/mpeg"
        assert answer.content
