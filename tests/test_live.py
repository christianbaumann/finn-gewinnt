import threading
import time
from unittest.mock import Mock

import cv2
import cv2_enumerate_cameras
import numpy as np
import pytest

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.source import CameraAccessError, CameraMissingError, CameraReadError


class FakeCapture:
    def __init__(self, opened=True, delivers=True, size=(720, 1280), delay=0.001, value=0):
        self.size = size
        self.delay = delay
        self.opened = opened
        self.delivers = delivers
        self.released = False
        self.value = value
        self.hang = None

    def isOpened(self):
        return self.opened

    def read(self):
        time.sleep(self.delay)
        if self.hang:
            self.hang.wait()
        if not self.delivers:
            return False, None
        return True, np.full((*self.size, 3), self.value, np.uint8)

    def release(self):
        self.released = True


def camera(index, is_usb=True):
    return live.CameraInfo(index, "Kamera", str(index), is_usb)


def test_selects_usb_cameras_only_ordered_by_unique_id():
    cameras = [camera(3, is_usb=False), camera(2), camera(0), camera(1)]

    assert [c.unique_id for c in live.select_cameras(cameras)] == ["0", "1", "2"]


def test_windows_leaves_out_the_built_in_camera(monkeypatch):
    monkeypatch.setattr(live.sys, "platform", "win32")
    built_in = live.CameraInfo(0, "Integrated Camera", "0", True)

    selected = live.select_cameras([built_in, camera(3), camera(1), camera(2)])

    assert [c.unique_id for c in selected] == ["1", "2", "3"]
    # Sie ersetzt auch keine fehlende Kamera
    with pytest.raises(CameraMissingError, match="2 USB-Kameras"):
        live.select_cameras([built_in, camera(1), camera(2)])


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_differently_named_cameras_are_accepted(platform, monkeypatch):
    monkeypatch.setattr(live.sys, "platform", platform)
    cameras = [live.CameraInfo(n, f"Kamera {n}", str(n), True) for n in range(3)]

    assert live.select_cameras(cameras) == cameras


def test_too_many_equal_cameras_are_reported():
    with pytest.raises(CameraMissingError, match="4 USB-Kameras"):
        live.select_cameras([camera(n) for n in range(4)])


@pytest.mark.parametrize(
    "platform,backend", [("darwin", cv2.CAP_AVFOUNDATION), ("win32", cv2.CAP_DSHOW)]
)
def test_lists_and_opens_with_the_same_backend(platform, backend, monkeypatch):
    used = []
    monkeypatch.setattr(live.sys, "platform", platform)
    monkeypatch.setattr(cv2_enumerate_cameras, "enumerate_cameras", lambda b: used.append(b) or [])
    monkeypatch.setattr(cv2, "VideoCapture", lambda index, b: used.append(b) or Mock())

    live.list_cameras()
    live.open_capture(0)

    assert used == [backend, backend]


@pytest.mark.parametrize("platform,compressed", [("darwin", False), ("win32", True)])
def test_only_windows_sets_mjpg_and_does_so_last(platform, compressed, monkeypatch):
    capture = Mock()
    monkeypatch.setattr(live.sys, "platform", platform)
    monkeypatch.setattr(cv2, "VideoCapture", lambda *_: capture)

    live.open_capture(0)

    settings = [call.args[0] for call in capture.set.call_args_list]
    assert (cv2.CAP_PROP_FOURCC in settings) == compressed
    assert (settings[-1] == cv2.CAP_PROP_FOURCC) == compressed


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


def test_lost_camera_delivers_black_images_and_does_not_slow_the_others(monkeypatch):
    monkeypatch.setattr(live, "READ_TIMEOUT_S", 0.1)
    captures = [FakeCapture(value=1) for _ in range(3)]
    with live.LiveCameras([0, 1, 2], lambda i: captures[i]) as cameras:
        cameras.survive_loss()
        captures[0].delivers = False
        cameras.read()

        start = time.monotonic()
        sets = [cameras.read().frames for _ in range(20)]

        # Ohne Wartezeit auf cam1 dauert ein Bildsatz nur rund 1 ms
        assert time.monotonic() - start < 20 * live.READ_TIMEOUT_S / 2
        lost, *others = sets[-1]
        assert lost.image.shape == (live.FRAME_HEIGHT, live.FRAME_WIDTH, 3)
        assert lost.image.max() == 0
        assert lost.timestamp >= start
        assert all(frame.image.max() == 1 for frame in others)

        captures[0].delivers = True
        time.sleep(0.05)
        assert cameras.read().frames[0].image.max() == 1


def test_all_cameras_lost_are_paced_at_the_frame_rate(monkeypatch):
    monkeypatch.setattr(live, "READ_TIMEOUT_S", 0.05)
    captures = [FakeCapture() for _ in range(3)]
    with live.LiveCameras([0, 1, 2], lambda i: captures[i]) as cameras:
        cameras.survive_loss()
        for capture in captures:
            capture.delivers = False
        cameras.read()

        start = time.monotonic()
        for _ in range(6):
            cameras.read()

        assert time.monotonic() - start >= 6 / live.FRAME_RATE


def test_lost_camera_is_an_error_without_survive_loss(monkeypatch):
    monkeypatch.setattr(live, "READ_TIMEOUT_S", 0.05)
    capture = FakeCapture()
    with live.LiveCameras([0], lambda _: capture) as cameras:
        capture.delivers = False

        with pytest.raises(CameraReadError, match="keine Bilder"):
            cameras.read()


def test_close_returns_while_a_camera_hangs(monkeypatch):
    monkeypatch.setattr(live, "READ_TIMEOUT_S", 0.05)
    capture = FakeCapture()
    cameras = live.LiveCameras([0], lambda _: capture)
    cameras.survive_loss()
    capture.hang = threading.Event()
    try:
        assert cameras.read().frames[0].image.max() == 0

        start = time.monotonic()
        cameras.close()

        assert time.monotonic() - start < 1
        assert not capture.released
    finally:
        capture.hang.set()
