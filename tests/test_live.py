import time

import numpy as np
import pytest

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.source import CameraAccessError, CameraMissingError, CameraReadError


class FakeCapture:
    def __init__(self, opened=True, delivers=True, size=(720, 1280), delay=0.001):
        self.size = size
        self.delay = delay
        self.opened = opened
        self.delivers = delivers
        self.released = False

    def isOpened(self):
        return self.opened

    def read(self):
        time.sleep(self.delay)
        return (True, np.zeros((*self.size, 3), np.uint8)) if self.delivers else (False, None)

    def release(self):
        self.released = True


def camera(index, is_usb=True):
    return live.CameraInfo(index, "Kamera", str(index), is_usb)


def test_selects_usb_cameras_only_ordered_by_unique_id():
    cameras = [camera(3, is_usb=False), camera(2), camera(0), camera(1)]

    assert [c.unique_id for c in live.select_cameras(cameras)] == ["0", "1", "2"]


def test_selection_follows_unique_id_when_index_changes():
    cameras = [
        live.CameraInfo(index, "Kamera", unique_id, True)
        for index, unique_id in ((2, "a"), (0, "b"), (1, "c"))
    ]

    assert [c.index for c in live.select_cameras(cameras, ["c", "a", "b"])] == [1, 2, 0]


def test_missing_usb_camera_is_reported():
    with pytest.raises(CameraMissingError, match="2 USB-Kameras"):
        live.select_cameras([camera(0), camera(1), camera(2, is_usb=False)])


@pytest.mark.parametrize("unique_ids", [["0", "1", "7"], ["0", "0", "1"]])
def test_rejects_unusable_selection(unique_ids):
    with pytest.raises(CameraMissingError):
        live.select_cameras([camera(0), camera(1), camera(2)], unique_ids)


def test_reads_one_frame_per_camera_and_records_timestamps():
    with live.LiveCameras([0, 1, 2], lambda _: FakeCapture()) as cameras:
        frames = cameras.read().frames
        _, records = cameras.record(0.05)

    assert [f.camera for f in frames] == ["cam1", "cam2", "cam3"]
    assert all(times for times, _ in records.values())


def test_camera_that_does_not_open_releases_the_others():
    captures = [FakeCapture(), FakeCapture(opened=False)]

    with pytest.raises(CameraAccessError, match="Kamera 1"):
        live.LiveCameras([0, 1], lambda i: captures[i])
    assert all(c.released for c in captures)


def test_camera_without_frames_is_reported(monkeypatch):
    monkeypatch.setattr(live, "WARMUP_TIMEOUT_S", 0.1)

    with pytest.raises(CameraReadError, match="keine Bilder"):
        live.LiveCameras([0], lambda _: FakeCapture(delivers=False))


def test_wrong_resolution_is_rejected():
    capture = FakeCapture(size=(480, 640))

    with pytest.raises(CameraAccessError, match="640x480"):
        live.LiveCameras([0], lambda _: capture)
    assert capture.released


def test_slow_warmup_is_not_a_read_error(monkeypatch):
    monkeypatch.setattr(live, "READ_TIMEOUT_S", 0.05)

    with live.LiveCameras([0], lambda _: FakeCapture(delay=0.01)) as cameras:
        assert cameras.read().frames
