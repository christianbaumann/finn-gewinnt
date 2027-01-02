import json
import socket
import threading
import time
from pathlib import Path

import httpx
import numpy as np
import pytest
from conftest import FIXTURE
from fastapi.testclient import TestClient

from finn_gewinnt import cli, storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.web import server
from finn_gewinnt.web.cameras import ReplayCatalog
from finn_gewinnt.web.mode_app import Switch
from finn_gewinnt.web.no_cameras_app import create_no_cameras_app


class FakeCameras:
    indices: list[int] = []

    def __init__(self, indices):
        FakeCameras.indices = indices

    def survive_loss(self):
        pass

    def read(self):
        image = np.zeros((720, 1280, 3), np.uint8)
        return FrameSet(tuple(Frame(f"cam{n}", image, 0.0) for n in (1, 2, 3)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


def test_saved_frames_can_be_replayed(tmp_path):
    image = np.full((720, 1280, 3), 7, np.uint8)
    frames = FrameSet(tuple(Frame(f"cam{n}", image, 0.0) for n in (1, 2, 3)))

    ids = {f"cam{n}": f"id-{n}" for n in (1, 2, 3)}
    storage.save_frames(frames, tmp_path, "empty", ids)
    storage.save_frames(frames, tmp_path, "darts", ids)

    for label in ("empty", "darts"):
        replayed = ReplaySource(tmp_path, label).read().frames
        assert all(np.array_equal(f.image, image) for f in replayed)


def test_snapshot_records_unique_id_per_camera(monkeypatch, tmp_path):
    found = [live.CameraInfo(i, "Kamera", unique_id, True) for i, unique_id in enumerate("abc")]
    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", FakeCameras)

    cli.main(["snapshot", "--cameras", "c", "a", "b", "--out", str(tmp_path)])

    cameras = json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))["cameras"]
    assert {name: c["unique_id"] for name, c in cameras.items()} == {
        "cam1": "c",
        "cam2": "a",
        "cam3": "b",
    }
    assert FakeCameras.indices == [2, 0, 1]


def test_missing_camera_gives_message_without_stacktrace(monkeypatch, capsys):
    monkeypatch.setattr(live, "list_cameras", lambda: [])

    assert cli.main(["measure"]) == 1
    assert capsys.readouterr().err.startswith("Fehler: 0 USB-Kameras")


@pytest.mark.parametrize("seconds", ["0", "-1"])
def test_rejects_non_positive_duration(seconds):
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["measure", "--seconds", seconds])


def test_unwritable_target_is_reported(tmp_path):
    target = tmp_path / "file"
    target.write_text("")

    with pytest.raises(RecordingError):
        storage.save_frames(FrameSet(()), target, "empty", {})


@pytest.mark.parametrize(
    "after,output",
    [("darts", "Feld D15, 30 Punkte, sicher (3 Kameras)"), ("empty", "unklar: keine Punkte")],
)
def test_detect_scores_new_dart(after, output, images, only_d15, calibrations, tmp_path, capsys):
    ids = {name: name for name in images}
    storage.save_calibration(tmp_path, images, ids, calibrations)
    frames = {"empty": images, "darts": only_d15}[after]
    storage.save_frames(
        FrameSet(tuple(Frame(n, i, 0.0) for n, i in frames.items())),
        tmp_path,
        "after",
        ids,
        calibrations,
    )
    control = tmp_path / "control"

    status = cli.main(["detect", str(tmp_path), "--after", "after", "--out", str(control)])

    assert status == 0
    assert output in capsys.readouterr().out
    assert len(list(control.glob("*-axis.png"))) == 3


def test_detect_scores_like_live_with_camera_positions(tmp_path, capsys):
    """Ohne Kameraorte zieht eine längs blickende Kamera den Dart in D11."""
    fixture = Path(__file__).parent / "fixtures" / "synth-lengthwise-1"

    status = cli.main(
        ["detect", str(fixture), "--before", "before", "--after", "after", "--out", str(tmp_path)]
    )

    assert status == 0
    assert "Feld 11, 11 Punkte, knapp (2 Kameras)" in capsys.readouterr().out


def test_detect_searches_again_like_live(
    faint_third_camera, images, only_d15, calibrations, tmp_path, capsys
):
    ids = {name: name for name in images}
    storage.save_calibration(tmp_path, images, ids, calibrations)
    for label, frames in (("before", images), ("after", only_d15)):
        frame_set = FrameSet(tuple(Frame(n, i, 0.0) for n, i in frames.items()))
        storage.save_frames(frame_set, tmp_path, label, ids, calibrations)

    status = cli.main(
        ["detect", str(tmp_path), "--before", "before", "--after", "after"]
        + ["--out", str(tmp_path / "control")]
    )

    assert status == 0
    assert "Feld D15, 30 Punkte, knapp (3 Kameras)" in capsys.readouterr().out


def test_live_without_calibration_gives_message(tmp_path, capsys):
    assert cli.main(["live", "--data", str(tmp_path)]) == 1
    assert "Keine lesbare Kalibrierung" in capsys.readouterr().err


def calibration_meta(names=("cam1", "cam2", "cam3")) -> str:
    entry = {"unique_id": "a", "board_to_image": np.eye(3).tolist(), "original_size": [9, 9]}
    return json.dumps({"cameras": {name: entry for name in names}})


def three_cameras():
    return [live.CameraInfo(n, "Kamera", f"replay-cam{n + 1}", True) for n in range(3)]


@pytest.fixture
def started(monkeypatch):
    """Protokoll der Schritte von `start`: Kalibrieren speichert, das Spiel wird nur vermerkt."""
    steps = []
    monkeypatch.setattr(live, "list_cameras", lambda: three_cameras())

    def calibrate(port, folder):
        steps.append("calibration")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "meta.json").write_text(calibration_meta(), encoding="utf-8")
        monkeypatch.setattr(storage, "load_references", lambda folder: {})

    monkeypatch.setattr(server, "calibrate_first", calibrate)
    monkeypatch.setattr(cli, "_play", lambda args, switching: steps.append("live"))
    return steps


@pytest.mark.parametrize(
    "meta,cause",
    [
        (None, "Keine lesbare Kalibrierung"),
        ("{kaputt", "Keine lesbare Kalibrierung"),
        ("[]", "Keine lesbare Kalibrierung"),
        ('{"cameras": []}', "Keine lesbare Kalibrierung"),
        (calibration_meta(), "fehlt oder ist unlesbar"),  # ohne Referenzbilder
    ],
)
def test_start_calibrates_first(meta, cause, started, tmp_path, capsys):
    if meta:
        (tmp_path / "meta.json").write_text(meta, encoding="utf-8")

    assert cli.main(["start", "--data", str(tmp_path)]) == 0

    assert started == ["calibration", "live"]
    assert cause in capsys.readouterr().out


def test_start_calibrates_when_a_camera_is_missing(started, tmp_path, capsys, monkeypatch):
    (tmp_path / "meta.json").write_text(calibration_meta(("cam1", "cam2")), encoding="utf-8")
    monkeypatch.setattr(storage, "load_references", lambda folder: {})

    assert cli.main(["start", "--data", str(tmp_path)]) == 0

    assert started == ["calibration", "live"]
    assert "unvollständig" in capsys.readouterr().out


def test_start_with_calibration_goes_to_live(started, tmp_path, images, calibrations):
    storage.save_calibration(tmp_path, images, {n: n for n in images}, calibrations)

    assert cli.main(["start", "--data", str(tmp_path)]) == 0

    assert started == ["live"]


def test_start_simulate_needs_neither_cameras_nor_calibration(monkeypatch, tmp_path):
    served = []
    monkeypatch.setattr(live, "list_cameras", lambda: pytest.fail("Kameras gesucht"))
    monkeypatch.setattr(server, "serve_simulation", lambda *args: served.append(args))
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)

    assert cli.main(["start", "--simulate", "--data", str(tmp_path / "none")]) == 0

    assert [store.folder for _, _, store in served] == [tmp_path / "simulation"]


def test_start_offers_the_simulation_without_cameras(monkeypatch, tmp_path, capsys):
    reported, served = [], []
    monkeypatch.setattr(live, "list_cameras", lambda: [])
    monkeypatch.setattr(
        server,
        "report_no_cameras",
        lambda port, problem, search: reported.append(problem) or Switch.SIMULATION,
    )
    monkeypatch.setattr(server, "serve_simulation", lambda *args: served.append(args))

    assert cli.main(["start", "--data", str(tmp_path)]) == 0

    assert reported[0].startswith("0 USB-Kameras")
    assert reported[0] in capsys.readouterr().out
    assert len(served) == 1


@pytest.mark.parametrize("content_type", [None, "text/plain", "multipart/form-data; boundary=a"])
def test_foreign_pages_cannot_switch_without_preflight(content_type):
    chosen = []
    app = create_no_cameras_app("fehlt", lambda: None, chosen.append)
    client = TestClient(app, base_url="http://127.0.0.1")
    headers = {"Content-Type": content_type} if content_type else {}

    answer = client.post("/api/mode", content=b'{"mode": "simulation"}', headers=headers)

    assert answer.status_code == 422
    assert not chosen


def test_every_server_names_itself():
    """Sonst wartet die Seite ewig, wenn wieder "Keine Kameras" folgt."""
    first, second = (
        TestClient(
            create_no_cameras_app("fehlt", lambda: None, lambda target: None),
            base_url="http://127.0.0.1",
        )
        for _ in range(2)
    )

    def server_of(client):
        return client.get("/api/mode").headers["X-Server"]

    assert server_of(first) == server_of(first) != server_of(second)


def test_calibration_replaces_a_broken_meta_file(tmp_path, images, calibrations):
    (tmp_path / "meta.json").write_text("{kaputt", encoding="utf-8")

    storage.save_calibration(tmp_path, images, {n: n for n in images}, calibrations)

    assert set(storage.load_calibrations(tmp_path)) == set(images)


@pytest.mark.parametrize("saves", [True, False])
def test_first_calibration_server_ends_with_saving(saves, monkeypatch, tmp_path):
    class Server:
        should_exit = False

        def __init__(self, app, port):
            self.app = app

        def run(self):
            if saves:
                client = TestClient(self.app, base_url="http://localhost")
                ids = ["replay-cam1", "replay-cam2", "replay-cam3"]
                assert client.get("/api/mode").json()["mode"] == "calibration"
                assert client.post("/api/capture", json={"ids": ids}).is_success
                for name, points in clicks.items():
                    client.post(f"/api/calibrate/{name}", json={"points": points})
                assert client.get("/api/mode").json()["switches"] == ["simulation"]
                assert client.post("/api/save", json={}).json()["continues"] is True
                assert self.should_exit

    truth = json.loads((FIXTURE / "calibration.json").read_text(encoding="utf-8"))
    clicks = {name: camera["clicks"] for name, camera in truth.items()}
    monkeypatch.setattr(server, "_server", Server)
    monkeypatch.setattr(server, "LiveCatalog", lambda: ReplayCatalog(FIXTURE))

    if saves:
        server.calibrate_first(1234, tmp_path)
        assert set(storage.load_calibrations(tmp_path)) == set(clicks)
    else:
        with pytest.raises(KeyboardInterrupt):
            server.calibrate_first(1234, tmp_path)


def wait_until(condition):
    deadline = time.monotonic() + 60
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.05)


def test_start_switches_to_the_game_page_under_the_same_address(
    monkeypatch, tmp_path, images, truth, capsys
):
    """Echte Server nacheinander auf einem Port, Kameras aus den gespeicherten Bildern."""

    class Cameras(FakeCameras):
        def read(self):
            time.sleep(0.01)
            return FrameSet(
                tuple(
                    Frame(f"cam{n}", images[f"cam{i + 1}"], time.monotonic())
                    for n, i in enumerate(FakeCameras.indices, 1)
                )
            )

    found = [live.CameraInfo(n, "Kamera", f"replay-cam{n + 1}", True) for n in range(3)]
    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", Cameras)
    monkeypatch.setattr(server, "LiveCatalog", lambda: ReplayCatalog(FIXTURE))
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)
    servers = []
    original = server._server

    def remember(app, port):
        servers.append(original(app, port))
        return servers[-1]

    monkeypatch.setattr(server, "_server", remember)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    data = tmp_path / "calibration"
    args = ["start", "--port", str(port), "--data", str(data), "--turns", str(tmp_path / "turns")]
    url = f"http://127.0.0.1:{port}"

    def start():
        servers.clear()
        thread = threading.Thread(target=cli.main, args=(args,), daemon=True)
        thread.start()
        wait_until(lambda: servers and servers[0].started)
        return thread

    def stop(thread):
        servers[-1].should_exit = True
        thread.join(60)
        assert not thread.is_alive()

    def mode():
        try:
            return httpx.get(f"{url}/api/mode", trust_env=False).json()["mode"]
        except httpx.TransportError:
            return None

    def calibrate():
        assert mode() == "calibration"
        with httpx.Client(base_url=url, trust_env=False, timeout=60) as client:
            ids = [camera.unique_id for camera in found]
            client.post("/api/capture", json={"ids": ids}).raise_for_status()
            for name, camera in truth.items():
                body = {"points": camera["clicks"]}
                client.post(f"/api/calibrate/{name}", json=body).raise_for_status()
            assert client.post("/api/save", json={}).json()["continues"] is True
        wait_until(lambda: mode() == "live")
        assert httpx.get(f"{url}/api/state", trust_env=False).is_success

    try:
        thread = start()
        calibrate()
        stop(thread)

        # Mit vollständiger Kalibrierung sofort die Spielseite
        thread = start()
        assert mode() == "live"
        stop(thread)

        capsys.readouterr()
        (data / "meta.json").write_text("{kaputt", encoding="utf-8")
        thread = start()
        assert "Keine lesbare Kalibrierung" in capsys.readouterr().out
        calibrate()
        stop(thread)
    finally:
        for running in servers:
            running.should_exit = True


def test_start_switches_between_cameras_and_simulation(monkeypatch, tmp_path, images, calibrations):
    """Echte Server nacheinander: keine Kameras, Spielseite, Simulation, zurück."""
    plugged, opened = [], []

    class Cameras(FakeCameras):
        def __init__(self, indices):
            super().__init__(indices)
            opened.append(True)

        def read(self):
            time.sleep(0.01)
            return FrameSet(
                tuple(Frame(f"cam{n}", images[f"cam{n}"], time.monotonic()) for n in (1, 2, 3))
            )

        def __exit__(self, *exc):
            opened.pop()

    monkeypatch.setattr(live, "list_cameras", lambda: list(plugged))
    monkeypatch.setattr(live, "LiveCameras", Cameras)
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)
    data = tmp_path / "calibration"
    ids = {f"cam{n}": f"replay-cam{n}" for n in (1, 2, 3)}
    storage.save_calibration(data, images, ids, calibrations)
    servers = []
    original = server._server

    def remember(app, port):
        servers.append(original(app, port))
        return servers[-1]

    monkeypatch.setattr(server, "_server", remember)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    args = ["start", "--port", str(port), "--data", str(data), "--turns", str(tmp_path / "turns")]
    client = httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=60)

    def mode():
        try:
            return client.get("/api/mode").json()["mode"]
        except httpx.TransportError:
            return None

    def switch(target, expected):
        assert client.post("/api/mode", json={"mode": target}).is_success
        wait_until(lambda: mode() == expected)

    def play(name):
        client.post("/api/players", json={"name": name}).raise_for_status()
        client.post("/api/game", json={"players": [name], "legs_to_win": 1}).raise_for_status()

    def players():
        game = client.get("/api/state").json()["game"]
        return [player["name"] for player in game["players"]] if game else []

    thread = threading.Thread(target=cli.main, args=(args,), daemon=True)
    thread.start()
    try:
        wait_until(lambda: mode() == "no_cameras")
        assert 'data-switch="camera"' in client.get("/").text
        for path in ("/mode.js", "/api/problem"):
            assert client.get(path).is_success
        answer = client.post("/api/mode", json={"mode": "camera"})
        assert answer.status_code == 409
        assert answer.json()["detail"].startswith("0 USB-Kameras")

        plugged.extend(three_cameras())
        switch("camera", "live")
        play("Anna")

        switch("simulation", "simulation")
        assert not opened
        assert players() == []
        play("Test")

        switch("camera", "live")
        assert opened == [True]
        assert players() == ["Anna"]
        assert client.get("/api/players").json() == ["Anna"]
        assert len(list((tmp_path / "games").iterdir())) == 1
        assert (tmp_path / "simulation" / "players.json").exists()

        switch("simulation", "simulation")
        assert players() == ["Test"]
        (data / "meta.json").unlink()
        switch("camera", "calibration")
        switch("simulation", "simulation")
    finally:
        client.close()
        servers[-1].should_exit = True
        thread.join(60)
    assert not thread.is_alive()


def test_live_opens_cameras_of_the_calibration(monkeypatch, tmp_path):
    found = [live.CameraInfo(i, "Kamera", unique_id, True) for i, unique_id in enumerate("abc")]
    monkeypatch.setattr(live, "list_cameras", lambda: found)
    monkeypatch.setattr(live, "LiveCameras", FakeCameras)
    cameras = {
        f"cam{n}": {"unique_id": i, "board_to_image": np.eye(3).tolist(), "original_size": [9, 9]}
        for n, i in enumerate("cab", start=1)
    }
    (tmp_path / "meta.json").write_text(json.dumps({"cameras": cameras}), encoding="utf-8")
    served = []
    monkeypatch.setattr(server, "serve_live", lambda *args: served.append(args))
    # Die Bildzuordnung prüft test_live_start.py
    monkeypatch.setattr(storage, "load_references", lambda folder: {})
    same = {name: name for name in cameras}
    monkeypatch.setattr(cli, "match_cameras", lambda *args: same)

    assert cli.main(["live", "--data", str(tmp_path), "--port", "1234"]) == 0

    assert FakeCameras.indices == [2, 0, 1]
    assert served[0][0] == 1234
    assert list(served[0][2]) == ["cam1", "cam2", "cam3"]
