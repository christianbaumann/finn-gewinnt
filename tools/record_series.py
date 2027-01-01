"""Geführte Aufnahme von Bildserien echter Würfe unter data/series/<Zeit>/.

Aufruf: uv run python -m tools.record_series
"""

import argparse
import json
import shutil
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import META_FILE
from finn_gewinnt.cameras.source import (
    CameraError,
    CameraMissingError,
    FrameSet,
    FrameSource,
    RecordingError,
    Renamed,
)
from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration, align, match_cameras
from finn_gewinnt.vision.dart_axis import change_mask, disc_mask
from finn_gewinnt.vision.scene import MOTION_PX, QUIET_S
from tools.record import LABEL, read_empty_board

ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = ROOT / "data" / "calibration"
SERIES = ROOT / "data" / "series"

SECONDS = 5.0
LEAD_S = 0.5
TAIL_S = 1.0
EMPTY_LABEL = "empty"
NO_DART = "-"

Read = Callable[[], FrameSet]
Calibrations = Mapping[str, tuple[str, Calibration]]


def _copied(frames: FrameSet) -> FrameSet:
    return FrameSet(tuple(replace(f, image=f.image.copy()) for f in frames.frames))


def _time(frames: FrameSet) -> float:
    return max(f.timestamp for f in frames.frames)


def collect(read: Read, seconds: float = SECONDS) -> list[FrameSet]:
    """Sammelt nur, ausgewertet und gespeichert wird danach."""
    series = [_copied(read())]
    # Die Toleranz fängt Rundungsfehler der Zeitstempel ab
    while _time(series[-1]) - _time(series[0]) < seconds - 1e-6:
        series.append(_copied(read()))
    return series


def connect(
    source: FrameSource,
    references: Mapping[str, np.ndarray],
    calibrations: Calibrations,
    source_ids: Mapping[str, str],
) -> tuple[Read, Calibrations]:
    """Ordnet die Kameras wie `live` am Bild zu, die gespeicherten IDs können veraltet sein."""
    images = {f.camera: f.image for f in source.read().frames}
    matrices = {name: calibration for name, (_, calibration) in calibrations.items()}
    assignment = match_cameras(references, matrices, images)
    if not assignment:
        raise CameraMissingError(
            "Die Kameras passen nicht zur Kalibrierung. Scheibe frei und beleuchtet? "
            "Sonst neu kalibrieren."
        )
    moved = [
        name
        for name, key in sorted(assignment.items())
        if align(references[name], images[key], matrices[name]).moved
    ]
    if moved:
        raise CameraMissingError(
            f"Seit dem Kalibrieren verrutscht: {', '.join(moved)}. Bitte neu kalibrieren."
        )
    read = Renamed(source, {key: name for name, key in assignment.items()}).read
    return read, {name: (source_ids[key], matrices[name]) for name, key in assignment.items()}


def _motion_times(series: list[FrameSet], calibrations: Calibrations) -> list[float]:
    """Zeiten der Bildsätze mit Bewegung in der Scheibe, gemessen wie in `Scene`."""
    areas = {}
    for name, (_, calibration) in calibrations.items():
        mask = disc_mask(calibration, board.BOARD_RADIUS)
        rows, cols = np.nonzero(mask)
        area = np.s_[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]
        areas[name] = area, mask[area]
    times = []
    for before, after in zip(series, series[1:], strict=False):
        old = {f.camera: f.image for f in before.frames}
        for frame in after.frames:
            area, disc = areas[frame.camera]
            changed = change_mask(old[frame.camera][area], frame.image[area]).astype(bool)
            if np.count_nonzero(changed & disc) >= MOTION_PX:
                times.append(_time(after))
                break
    return times


def _trimmed(series: list[FrameSet], first: float, last: float) -> list[FrameSet]:
    return [s for s in series if first - LEAD_S - 1e-6 <= _time(s) <= last + TAIL_S + 1e-6]


def save(
    folder: Path,
    empty: FrameSet,
    series: list[FrameSet],
    calibrations: Calibrations,
    expected: str | None,
) -> None:
    """Der Ordner erscheint erst vollständig, geschrieben wird daneben in <out>.tmp."""
    ids = {name: unique_id for name, (unique_id, _) in calibrations.items()}
    matrices = {name: calibration for name, (_, calibration) in calibrations.items()}
    out = folder.parent.resolve()
    drafts = out.with_name(f"{out.name}.tmp")
    draft = drafts / folder.name
    try:
        storage.save_frames(empty, draft, EMPTY_LABEL, ids, matrices, crop=False)
        for number, frames in enumerate(series, start=1):
            storage.save_frames(frames, draft, f"{number:04}", ids, matrices, crop=False)
        start = min(f.timestamp for f in series[0].frames)
        times: dict[str, list[float]] = {}
        for frames in series:
            for frame in frames.frames:
                times.setdefault(frame.camera, []).append(frame.timestamp - start)
        meta_path = draft / META_FILE
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta |= {"times": times, "expected": expected}
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        out.mkdir(parents=True, exist_ok=True)
        storage._replace_folder(draft, out / folder.name)
    except OSError as error:
        raise RecordingError(f"Speichern nach {folder} fehlgeschlagen: {error}") from error
    finally:
        shutil.rmtree(drafts, ignore_errors=True)


def _drain_keyboard() -> None:
    """Während Aufnahme und Speichern Getipptes darf keine spätere Frage beantworten."""
    if not sys.stdin.isatty():
        return
    if sys.platform == "win32":
        import msvcrt

        while msvcrt.kbhit():
            msvcrt.getwch()
    else:
        import termios

        termios.tcflush(sys.stdin, termios.TCIFLUSH)


def _ask(prompt: str) -> str:
    _drain_keyboard()
    return input(prompt)


def _ask_field(ask: Callable[[str], str], show: Callable[[str], None]) -> str | None:
    while True:
        text = ask("  Feld (20, D16, T19, 25, BULL, 0), - = kein neuer Dart: ").strip().upper()
        if text == NO_DART:
            return None
        if LABEL.fullmatch(text):
            return text
        # Leer fragt wortlos erneut
        if text:
            show("  Nicht verstanden.")


def _record_one(
    read: Read,
    empty: FrameSet,
    calibrations: Calibrations,
    out: Path,
    ask: Callable[[str], str],
    show: Callable[[str], None],
) -> Path | None:
    """Eine Serie, ihre Bilder werden mit dem Ende wieder freigegeben."""
    show(f"  Aufnahme läuft {SECONDS:.0f} s, jetzt werfen ...")
    series = collect(read)
    show("  Aufnahme fertig.")
    motion = _motion_times(series, calibrations)
    if not motion:
        show("  Keine Bewegung in der Scheibe, nichts gespeichert.")
        return None
    if motion[0] - _time(series[0]) < QUIET_S or _time(series[-1]) - motion[-1] < QUIET_S:
        show("  Bewegung bis an den Rand der Aufnahme: besser mit v verwerfen und wiederholen.")
    series = _trimmed(series, motion[0], motion[-1])
    expected = _ask_field(ask, show)
    folder = out / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    show(f"  Speichere {len(series)} Bildsätze ...")
    save(folder, empty, series, calibrations, expected)
    show(f"  Gespeichert: {folder} (Feld: {expected or 'keines'})")
    return folder


def _discard(saved: list[Path], show: Callable[[str], None]) -> None:
    try:
        shutil.rmtree(saved[-1])
    except OSError:
        # Unter Windows hält etwa ein Virenscanner den Ordner kurz offen
        show(f"  {saved[-1]} lässt sich nicht löschen, nochmals v oder von Hand.")
        return
    show(f"  Serie verworfen: {saved.pop()}")


def run(
    read: Read,
    calibrations: Calibrations,
    out: Path,
    ask: Callable[[str], str] = _ask,
    show: Callable[[str], None] = print,
    reference: Mapping[str, np.ndarray] | None = None,
) -> None:
    """Mit dem Kalibrierbild `reference` wird die leere Scheibe auf vergessene Darts geprüft."""
    if ask("Darts ziehen, Hand weg, dann Enter (leere Scheibe): ").strip().lower() == "q":
        return
    frames = read_empty_board(read, reference, calibrations, ask) if reference else read()
    if frames is None:
        return
    empty = _copied(frames)
    saved: list[Path] = []
    while True:
        answer = ask(
            f"\nSerie {len(saved) + 1}: Enter = aufnehmen, v = letzte verwerfen, q = Ende: "
        )
        answer = answer.strip().lower()
        if answer == "q":
            break
        if answer == "v":
            if saved:
                _discard(saved, show)
            else:
                show("  Noch keine Serie in diesem Lauf.")
        elif answer:
            show("  Nicht verstanden.")
        elif folder := _record_one(read, empty, calibrations, out, ask, show):
            saved.append(folder)
    show(f"{len(saved)} Serien in {out}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bildserien echter Würfe aufnehmen")
    parser.add_argument("--data", type=Path, default=CALIBRATION, help="Kalibrierung")
    parser.add_argument("--out", type=Path, default=SERIES, help="Zielordner der Serien")
    args = parser.parse_args(argv)
    try:
        saved = storage.load_calibrations(args.data)
        references = storage.load_references(args.data)
        found = live.list_cameras()
        try:
            selected = live.select_cameras(found, [saved[name][0] for name in sorted(saved)])
        except CameraMissingError:
            # Nach dem Umstecken, welche Kamera welche ist, zeigt das Bild
            selected = live.select_cameras(found)
        with live.LiveCameras([c.index for c in selected]) as cameras:
            source_ids = {f"cam{n}": c.unique_id for n, c in enumerate(selected, start=1)}
            read, calibrations = connect(cameras, references, saved, source_ids)
            run(read, calibrations, args.out, reference=references)
    except CameraError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
