import numpy as np
import pytest

from finn_gewinnt import cli
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError


def test_saved_frames_can_be_replayed(tmp_path):
    image = np.full((720, 1280, 3), 7, np.uint8)
    frames = FrameSet(tuple(Frame(f"cam{n}", image, 0.0) for n in (1, 2, 3)))

    cli.save_frames(frames, tmp_path, "empty")
    cli.save_frames(frames, tmp_path, "darts")

    for label in ("empty", "darts"):
        replayed = ReplaySource(tmp_path, label).read().frames
        assert all(np.array_equal(f.image, image) for f in replayed)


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
        cli.save_frames(FrameSet(()), target, "empty")
