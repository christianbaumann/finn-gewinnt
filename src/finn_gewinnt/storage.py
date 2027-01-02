"""Bildsätze und Kalibrierung auf der Platte, lesbar mit ReplaySource."""

import contextlib
import json
import shutil
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from finn_gewinnt.cameras.replay import META_FILE, ReplaySource
from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.image_file import write_image
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.scene import Shot

CALIBRATION_LABEL = "empty"
CROP_MARGIN_PX = 20
# Windows verweigert das Umbenennen kurz, solange etwa ein Virenscanner den Ordner offen hält
RENAME_TRIES = 10
RENAME_PAUSE_S = 0.1


def _crop_box(calibration: Calibration) -> tuple[int, int, int, int]:
    """Umschließendes Rechteck der Scheibe samt Rand: x0, y0, x1, y1."""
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
    crop: bool = True,
) -> None:
    """Speichert je Kamera ein Bild, mit Kalibrierung auf die Scheibe zugeschnitten.

    Ohne `crop` bleibt das Bild ganz, die Kalibrierung wird trotzdem gespeichert.
    """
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
                if crop:
                    x0, y0, x1, y1 = _crop_box(calibration)
                    image = image[y0:y1, x0:x1]
                    entry["crop_offset"] = [x0, y0]
                entry["board_to_image"] = calibration.board_to_image.tolist()
            path = folder / f"{frame.camera}-{label}.png"
            _check_compatible(folder, path, frame.camera, cameras.get(frame.camera), entry)
            write_image(path, image)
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
    try:
        load_calibrations(folder)
    except RecordingError:
        # Eine kaputte meta.json lässt sich nicht ergänzen, sie wird ersetzt
        with contextlib.suppress(OSError):
            (folder / META_FILE).unlink(missing_ok=True)
    frames = FrameSet(tuple(Frame(name, image, 0.0) for name, image in images.items()))
    save_frames(frames, folder, CALIBRATION_LABEL, camera_ids, calibrations)


def _result(point: board.BoardPoint | None, score: board.Score | None) -> dict:
    return {
        "field": score.label if score else None,
        "points": score.points if score else None,
        "position": [point.x, point.y] if point else None,
    }


def _recognized(dart: Dart) -> dict | None:
    if dart.by_hand:
        return None
    score = score_at(dart.point) if dart.point else None
    return {
        **_result(dart.point, score),
        "cameras": dart.cameras,
        "confidence": dart.confidence.value,
    }


def _replace_folder(draft: Path, folder: Path) -> None:
    for attempt in range(1, RENAME_TRIES + 1):
        shutil.rmtree(folder, ignore_errors=True)
        try:
            draft.rename(folder)
            return
        except OSError:
            if attempt == RENAME_TRIES:
                raise
            time.sleep(RENAME_PAUSE_S)


def save_turn(
    folder: Path,
    darts: Sequence[tuple[Dart, Shot | None, bool]],
    camera_ids: Mapping[str, str],
    calibrations: Mapping[str, Calibration],
    verified: bool,
) -> None:
    """Ersetzt den Ordner einer Aufnahme.

    Je Dart: Treffer, Bilder (fehlen bei ergänzten ohne Änderung im Bild) und ob er gelöscht ist.
    Nach `verified` zählen nur ausdrücklich bestätigte Aufnahmen als geprüft.
    """
    draft = folder.with_name(f"{folder.name}.tmp")
    try:
        shutil.rmtree(draft, ignore_errors=True)
        draft.mkdir(parents=True)
        entries = []
        empties: list[tuple[Mapping[str, np.ndarray], str]] = []

        def save(images: Mapping[str, np.ndarray], label: str) -> str:
            frames = FrameSet(tuple(Frame(n, i, 0.0) for n, i in images.items()))
            save_frames(frames, draft, label, camera_ids, calibrations, crop=False)
            return label

        for number, (dart, shot, removed) in enumerate(darts, start=1):
            entry = {
                "before": None,
                "after": None,
                "empty": None,
                "changed": [],
                "recognized": _recognized(dart),
                "confirmed": None if removed else _result(dart.position, dart.score),
            }
            if shot:
                for key, images in (("before", shot.before), ("after", shot.after)):
                    entry[key] = save(images, f"dart{number}-{key}")
                # Gilt fast immer für die ganze Aufnahme und wird dann nur einmal gespeichert
                label = next((name for images, name in empties if images is shot.empty), None)
                if label is None:
                    label = save(shot.empty, f"empty{len(empties) + 1}")
                    empties.append((shot.empty, label))
                entry["empty"] = label
                entry["changed"] = list(shot.changed)
            entries.append(entry)
        meta_path = draft / META_FILE
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        meta |= {"verified": verified, "darts": entries}
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        _replace_folder(draft, folder)
    except OSError as error:
        raise RecordingError(f"Speichern nach {folder} fehlgeschlagen: {error}") from error


def revoke_turn(folder: Path) -> None:
    """Die Aufnahme gilt nicht mehr als geprüft, Bilder und Ergebnisse bleiben."""
    path = folder / META_FILE
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
        meta["verified"] = False
        draft = path.with_name(f"{path.name}.tmp")
        draft.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        draft.replace(path)
    except (OSError, ValueError, TypeError) as error:
        raise RecordingError(f"Speichern nach {path} fehlgeschlagen: {error}") from error


@dataclass(frozen=True)
class SavedDart:
    field: str | None  # bestätigtes Ergebnis, None: blieb unklar
    point: board.BoardPoint | None
    removed: bool
    by_hand: bool
    changed: tuple[str, ...]
    before: str | None  # Label der Bilder
    after: str | None
    empty: str | None  # leere Scheibe
    # Nachgeprüftes Soll des Ereignisses, auch leer. None: es gilt `field`
    expected: tuple[str, ...] | None = None


def load_turn(folder: Path) -> tuple[bool, list[SavedDart]]:
    """Ob die Aufnahme geprüft ist, und ihre Darts."""
    path = folder / META_FILE
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
        darts = []
        # Ältere Aufnahmen speichern keine leere Scheibe, vor dem ersten Dart ist sie es meist
        first = next((e["before"] for e in meta["darts"] if e["before"]), None)
        for entry in meta["darts"]:
            confirmed = entry["confirmed"]
            result = confirmed or {"field": None, "position": None}
            position = result["position"]
            darts.append(
                SavedDart(
                    result["field"],
                    board.BoardPoint(*position) if position else None,
                    confirmed is None,
                    entry["recognized"] is None,
                    tuple(entry["changed"]),
                    entry["before"],
                    entry["after"],
                    entry.get("empty", first),
                    tuple(entry["expected"]) if "expected" in entry else None,
                )
            )
        return meta["verified"], darts
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RecordingError(f"Keine lesbare Aufnahme in {path}.") from error


def load_images(folder: Path, label: str) -> dict[str, np.ndarray]:
    return {f.camera: f.image for f in ReplaySource(folder, label).read().frames}


def load_references(folder: Path) -> dict[str, np.ndarray]:
    """Je Kameraname das Bild, an dem kalibriert wurde."""
    return load_images(folder, CALIBRATION_LABEL)


def save_camera_ids(folder: Path, camera_ids: Mapping[str, str]) -> None:
    """Nach dem Umstecken gehört zu einer Kalibrierung eine andere unique ID."""
    path = folder / META_FILE
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
        for name, unique_id in camera_ids.items():
            meta["cameras"][name]["unique_id"] = unique_id
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        raise RecordingError(f"Speichern nach {path} fehlgeschlagen: {error}") from error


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
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise RecordingError(f"Keine lesbare Kalibrierung in {path}.") from error
