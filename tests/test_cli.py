import json

import numpy as np
import pytest

from finn_gewinnt import cli, storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError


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
