import json
from pathlib import Path

import numpy as np
import pytest

from finn_gewinnt import app_info, storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.domain import board
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.image_file import read_image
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
    shot = Shot(images, only_d15, images, ("cam1",))

    storage.save_turn(tmp_path / "turn", [(Dart(), shot, False)], ids, calibrations, True)

    for label, expected in (("dart1-before", images), ("dart1-after", only_d15)):
        for name, image in expected.items():
            saved = read_image(tmp_path / "turn" / f"{name}-{label}.png")
            assert np.array_equal(saved, image)
    loaded = storage.load_calibrations(tmp_path / "turn")
    assert np.allclose(loaded["cam2"][1].board_to_image, calibrations["cam2"].board_to_image)


def test_saved_turn_is_recognized_like_the_live_images(tmp_path, images, only_d15, calibrations):
    live = recognize(images, only_d15, images, calibrations, list(calibrations))
    shot = Shot(images, only_d15, images, tuple(calibrations))
    ids = {name: name for name in images}

    storage.save_turn(tmp_path / "turn", [(Dart(), shot, False)], ids, calibrations, True)

    before, after = (
        storage.load_images(tmp_path / "turn", label) for label in ("dart1-before", "dart1-after")
    )
    assert recognize(before, after, images, calibrations, list(calibrations)) == live


def test_turn_names_the_code_that_saved_it(tmp_path, images, calibrations, monkeypatch):
    info = app_info.AppInfo("1.2.3", False, "abc")
    monkeypatch.setattr(storage, "app_info", lambda: info)

    storage.save_turn(tmp_path / "turn", [], {n: n for n in images}, calibrations, True)

    meta = json.loads((tmp_path / "turn" / "meta.json").read_text(encoding="utf-8"))
    assert meta["app"] == {"version": "1.2.3", "installed": False, "commit": "abc"}


def test_turn_is_saved_without_git(tmp_path, images, calibrations, monkeypatch):
    monkeypatch.delenv("FINN_GEWINNT_INSTALLED", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    app_info.app_info.cache_clear()

    storage.save_turn(tmp_path / "turn", [], {n: n for n in images}, calibrations, True)

    app_info.app_info.cache_clear()
    meta = json.loads((tmp_path / "turn" / "meta.json").read_text(encoding="utf-8"))
    assert meta["app"]["commit"] is None


def test_turn_without_app_loads_as_before(tmp_path, images, only_d15, calibrations):
    ids = {name: name for name in images}
    folder = tmp_path / "turn"
    shot = Shot(images, only_d15, images, ("cam1",))
    storage.save_turn(folder, [(Dart(), shot, False)], ids, calibrations, True)
    loaded = storage.load_turn(folder)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    del meta["app"]
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")

    assert storage.load_turn(folder) == loaded


def test_empty_board_is_saved_once_per_turn(tmp_path, images, only_d15, darts, calibrations):
    ids = {name: name for name in images}
    shots = [Shot(images, only_d15, images, ("cam1",)), Shot(only_d15, darts, images, ("cam1",))]

    storage.save_turn(
        tmp_path / "turn", [(Dart(), shot, False) for shot in shots], ids, calibrations, True
    )

    _, saved = storage.load_turn(tmp_path / "turn")
    assert [dart.empty for dart in saved] == ["empty1", "empty1"]
    assert len(list((tmp_path / "turn").glob("cam1-empty*.png"))) == 1
    empty = storage.load_images(tmp_path / "turn", "empty1")
    assert all(np.array_equal(empty[name], image) for name, image in images.items())


def test_older_turn_uses_image_before_first_dart_as_empty_board(
    tmp_path, images, only_d15, darts, calibrations
):
    ids = {name: name for name in images}
    shots = [Shot(images, only_d15, images, ("cam1",)), Shot(only_d15, darts, images, ("cam1",))]
    folder = tmp_path / "turn"
    storage.save_turn(folder, [(Dart(), shot, False) for shot in shots], ids, calibrations, True)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    for entry in meta["darts"]:
        del entry["empty"]
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")

    assert [dart.empty for dart in storage.load_turn(folder)[1]] == ["dart1-before"] * 2


def test_revoked_turn_keeps_its_images_and_results(tmp_path, images, only_d15, calibrations):
    ids = {name: name for name in images}
    folder = tmp_path / "turn"
    shot = Shot(images, only_d15, images, ("cam1",))
    storage.save_turn(folder, [(Dart(), shot, False)], ids, calibrations, True)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    written = {path: path.stat().st_mtime_ns for path in folder.glob("*.png")}

    storage.revoke_turn(folder)

    assert json.loads((folder / "meta.json").read_text(encoding="utf-8")) == meta | {
        "verified": False
    }
    assert {path: path.stat().st_mtime_ns for path in folder.glob("*.png")} == written
    with pytest.raises(RecordingError):
        storage.revoke_turn(tmp_path / "fehlt")


def test_failed_revocation_keeps_the_old_meta(tmp_path, images, calibrations, monkeypatch):
    folder = tmp_path / "turn"
    storage.save_turn(folder, [], {n: n for n in images}, calibrations, True)
    before = (folder / "meta.json").read_bytes()

    def fail(*args):
        raise OSError("Platte voll")

    monkeypatch.setattr(Path, "replace", fail)

    with pytest.raises(RecordingError, match="Platte voll"):
        storage.revoke_turn(folder)
    assert (folder / "meta.json").read_bytes() == before
