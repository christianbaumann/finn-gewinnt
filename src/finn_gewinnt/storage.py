"""Bildsätze und Kalibrierung auf der Platte, lesbar mit ReplaySource."""

import json
from collections.abc import Mapping
from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt.cameras.replay import META_FILE
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration

CALIBRATION_LABEL = "empty"
CROP_MARGIN_PX = 20


def _crop_box(calibration: Calibration) -> tuple[int, int, int, int]:
    """Umschließendes Rechteck der Scheibe samt Rand im Bild."""
    circle = [board.polar(board.BOARD_RADIUS, d) for d in range(0, 360, 5)]
    pixels = calibration.project(np.array([(p.x, p.y) for p in circle]))
    x0, y0 = np.maximum(pixels.min(0).astype(int) - CROP_MARGIN_PX, 0)
    x1, y1 = np.minimum(pixels.max(0).astype(int) + CROP_MARGIN_PX, calibration.size)
    return int(x0), int(y0), int(x1), int(y1)


def _check_compatible(folder: Path, path: Path, camera: str, old: dict | None, new: dict) -> None:
    """meta.json gilt für alle Bilder einer Kamera, andere Label dürfen nicht kippen."""
    if old is None or all(old.get(k) == new.get(k) for k in ("crop_offset", "board_to_image")):
        return
    if any(other != path for other in folder.glob(f"{camera}-*.png")):
        raise RecordingError(
            f"In {folder} liegen Bilder mit anderem Zuschnitt. Bitte anderen Zielordner wählen."
        )


def save_frames(
    frames: FrameSet,
    folder: Path,
    label: str,
    camera_ids: Mapping[str, str],
    calibrations: Mapping[str, Calibration] | None = None,
) -> None:
    """Speichert je Kamera ein Bild, mit Kalibrierung auf die Scheibe zugeschnitten."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        meta_path = folder / META_FILE
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        cameras = meta.setdefault("cameras", {})
        for frame in frames.frames:
            height, width = frame.image.shape[:2]
            entry = {
                "unique_id": camera_ids[frame.camera],
                "crop_offset": [0, 0],
                "original_size": [width, height],
            }
            image = frame.image
            if calibrations:
                calibration = calibrations[frame.camera]
                x0, y0, x1, y1 = _crop_box(calibration)
                image = image[y0:y1, x0:x1]
                entry["crop_offset"] = [x0, y0]
                entry["board_to_image"] = calibration.board_to_image.tolist()
            path = folder / f"{frame.camera}-{label}.png"
            _check_compatible(folder, path, frame.camera, cameras.get(frame.camera), entry)
            if not cv2.imwrite(str(path), image):
                raise RecordingError(f"{path} lässt sich nicht schreiben.")
            cameras[frame.camera] = entry
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except (OSError, ValueError) as error:
        raise RecordingError(f"Speichern nach {folder} fehlgeschlagen: {error}") from error


def save_calibration(
    folder: Path,
    images: Mapping[str, np.ndarray],
    camera_ids: Mapping[str, str],
    calibrations: Mapping[str, Calibration],
) -> None:
    frames = FrameSet(tuple(Frame(name, image, 0.0) for name, image in images.items()))
    save_frames(frames, folder, CALIBRATION_LABEL, camera_ids, calibrations)


def load_calibrations(folder: Path) -> dict[str, tuple[str, Calibration]]:
    """Je Kameraname die unique ID und die Kalibrierung."""
    path = folder / META_FILE
    try:
        cameras = json.loads(path.read_text(encoding="utf-8"))["cameras"]
        return {
            name: (
                entry["unique_id"],
                Calibration(np.array(entry["board_to_image"]), tuple(entry["original_size"])),
            )
            for name, entry in cameras.items()
        }
    except (OSError, ValueError, KeyError) as error:
        raise RecordingError(f"Keine lesbare Kalibrierung in {path}.") from error
