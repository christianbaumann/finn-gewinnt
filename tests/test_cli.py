import json
from pathlib import Path

import numpy as np
import pytest

from finn_gewinnt import cli, storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.web import server


class FakeCameras:
    indices: list[int] = []

    def __init__(self, indices):
        FakeCameras.indices = indices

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
