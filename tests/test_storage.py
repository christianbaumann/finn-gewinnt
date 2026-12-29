import json

import cv2
import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.domain import board
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.vision.scene import Shot, recognize


def test_saved_calibration_is_cropped_and_reusable(tmp_path, images, calibrations):
    ids = {name: f"id-{name}" for name in images}

    storage.save_calibration(tmp_path, images, ids, calibrations)

    loaded = storage.load_calibrations(tmp_path)
    cameras = json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))["cameras"]
    for frame in ReplaySource(tmp_path, "empty").read().frames:
        unique_id, calibration = loaded[frame.camera]
        assert unique_id == f"id-{frame.camera}"
        assert np.allclose(calibration.board_to_image, calibrations[frame.camera].board_to_image)
        assert any(cameras[frame.camera]["crop_offset"])
        # Innerhalb der Doubles bleibt das Bild unverändert
        points = np.array([(p.x, p.y) for d in range(0, 360, 9) for p in [board.polar(170, d)]])
        for x, y in calibration.project(points).astype(int):
            if 0 <= x < 1280 and 0 <= y < 720:
                assert np.array_equal(frame.image[y, x], images[frame.camera][y, x])


def test_snapshot_into_calibration_folder_keeps_calibration(tmp_path, images, calibrations):
    ids = {name: f"id-{name}" for name in images}
    storage.save_calibration(tmp_path, images, ids, calibrations)
    frames = FrameSet(tuple(Frame(name, image, 0.0) for name, image in images.items()))

    with pytest.raises(RecordingError, match="anderen Zielordner"):
        storage.save_frames(frames, tmp_path, "darts", ids)

    assert storage.load_calibrations(tmp_path)
    storage.save_calibration(tmp_path, images, ids, calibrations)


def test_turn_keeps_full_images(tmp_path, images, only_d15, calibrations):
    ids = {name: name for name in images}
    shot = Shot(images, only_d15, ("cam1",))

    storage.save_turn(tmp_path / "turn", [(Dart(), shot, False)], ids, calibrations, True)

    for label, expected in (("dart1-before", images), ("dart1-after", only_d15)):
        for name, image in expected.items():
            saved = cv2.imread(str(tmp_path / "turn" / f"{name}-{label}.png"))
            assert np.array_equal(saved, image)
    loaded = storage.load_calibrations(tmp_path / "turn")
    assert np.allclose(loaded["cam2"][1].board_to_image, calibrations["cam2"].board_to_image)


def test_saved_turn_is_recognized_like_the_live_images(tmp_path, images, only_d15, calibrations):
    live = recognize(images, only_d15, calibrations, list(calibrations))
    shot = Shot(images, only_d15, tuple(calibrations))
    ids = {name: name for name in images}

    storage.save_turn(tmp_path / "turn", [(Dart(), shot, False)], ids, calibrations, True)

    before, after = (
        storage.load_images(tmp_path / "turn", label) for label in ("dart1-before", "dart1-after")
    )
    assert recognize(before, after, calibrations, list(calibrations)) == live
