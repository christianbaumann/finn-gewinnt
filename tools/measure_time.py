"""Zeit je Dart mit 3D-Dart: Regeln, Anpassung und Ruhe, an gespeicherten Aufnahmen.

Für den Rechner, auf dem gespielt wird. Die Erkennung nutzt `fit_dart` und `fit_darts` noch nicht,
alles läuft hier nacheinander in einem Prozess. "Weitere Darts" ist, was `fit_darts` länger rechnet
als `fit_dart`.

```sh
uv run python tools/measure_time.py data/turns data/turns-check data/turns-check2
```
"""

import argparse
import statistics
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import CameraError, RecordingError
from finn_gewinnt.domain.turn import MAX_DARTS, Confidence
from finn_gewinnt.vision.dart_fit import fit_dart, fit_darts
from finn_gewinnt.vision.scene import QUIET_S, recognize


@dataclass(frozen=True)
class Timing:
    name: str  # Aufnahme und Nummer des Darts
    rules: float  # s
    fit: float  # s
    close: bool  # Regeln melden nicht "sicher"
    further: float = 0.0  # s, Suche nach weiteren Darts derselben Änderung

    @property
    def total(self) -> float:
        return QUIET_S + self.rules + self.fit + self.further


def _time(
    folder: Path, dart: storage.SavedDart, calibrations: dict, name: str, missing: int
) -> Timing:
    """`missing`: so viele Darts fehlen der Aufnahme vor diesem Wurf."""
    before, after, empty = (
        storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)
    )
    changed = {camera: calibrations[camera] for camera in dart.changed}
    start = time.perf_counter()
    found = recognize(before, after, empty, calibrations, dart.changed)
    middle = time.perf_counter()
    fit_dart(before, after, empty, changed, found.axes)
    fitted = time.perf_counter()
    fit_darts(before, after, empty, changed, found.axes, limit=missing)
    end = time.perf_counter()
    close = found.hit is None or found.hit.confidence is not Confidence.SURE
    fit = fitted - middle
    return Timing(name, middle - start, fit, close, max(end - fitted - fit, 0.0))


def measure(folders: Sequence[Path]) -> list[Timing]:
    """Alle Darts mit Bildern, ob bestätigt oder nicht."""
    timings = []
    for turns in folders:
        for meta in sorted(turns.glob("*/meta.json")):
            folder = meta.parent
            # Rest eines abgebrochenen Speicherns
            if folder.suffix == ".tmp":
                continue
            _, darts = storage.load_turn(folder)
            shown = [
                (number, dart)
                for number, dart in enumerate(darts, start=1)
                if dart.before and dart.after and not dart.removed
            ]
            if not shown:
                continue
            saved = storage.load_calibrations(folder)
            calibrations = {camera: c for camera, (_, c) in saved.items()}
            for number, dart in shown:
                name = f"{turns.name}/{folder.name} Dart {number}"
                missing = max(MAX_DARTS - number + 1, 1)
                timings.append(_time(folder, dart, calibrations, name, missing))
    if not timings:
        raise RecordingError(f"Keine Darts mit Bildern in {', '.join(map(str, folders))}.")
    return timings


def _line(title: str, seconds: Sequence[float]) -> str:
    return f"  {title:<22} Median {statistics.median(seconds):.2f} s, max. {max(seconds):.2f} s"


def format_report(timings: Sequence[Timing]) -> str:
    close = [t.total for t in timings if t.close]
    lines = [
        f"{len(timings)} Darts",
        _line("Regeln", [t.rules for t in timings]),
        _line("3D-Dart", [t.fit for t in timings]),
        _line("Weitere Darts", [t.further for t in timings]),
        _line(f"Summe mit {QUIET_S:g} s Ruhe", [t.total for t in timings]),
    ]
    if close:
        lines.append(_line(f'davon "knapp" ({len(close)})', close))
    slowest = max(timings, key=lambda t: t.total)
    lines.append(f"Langsamster: {slowest.name}")
    return "\n".join(lines)


def main(args: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", nargs="+", type=Path, help="Ordner mit Aufnahmen")
    folders = parser.parse_args(args).folders
    # Eine Konsole ohne UTF-8 soll an keinem Ordnernamen scheitern
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
    try:
        print(format_report(measure(folders)))
    except CameraError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
