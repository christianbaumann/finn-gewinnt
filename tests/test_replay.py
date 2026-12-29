from pathlib import Path

import numpy as np
import pytest

from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.image_file import read_image

FIXTURE = Path(__file__).parent / "fixtures" / "throw-01"


@pytest.mark.parametrize("label", ["empty", "darts"])
def test_delivers_fixture_in_original_coordinates(label):
    frames = ReplaySource(FIXTURE, label).read().frames

    assert [f.camera for f in frames] == ["cam1", "cam2", "cam3"]
    for frame, offset in zip(frames, (190, 80, 120), strict=True):
        crop = read_image(FIXTURE / f"{frame.camera}-{label}.png")
        assert frame.image.shape == (720, 1280, 3)
        assert np.array_equal(frame.image[offset : offset + crop.shape[0]], crop)
        assert not frame.image[:offset].any()


def test_missing_meta_is_reported(tmp_path):
    with pytest.raises(RecordingError, match="meta.json"):
        ReplaySource(tmp_path, "empty")


def test_missing_image_is_reported():
    with pytest.raises(RecordingError, match="cam1-nothing.png"):
        ReplaySource(FIXTURE, "nothing").read()
