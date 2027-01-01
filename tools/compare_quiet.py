"""Spielt Bildserien mit mehreren Ruhezeiten ab und vergleicht die Treffer mit 0,3 s.

Aufruf: uv run python -m tools.compare_quiet
"""

import argparse
import contextlib
import json
import statistics
import sys
from collections.abc import Iterator, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import META_FILE, ReplaySource
from finn_gewinnt.cameras.source import CameraError, Frame, FrameSet, RecordingError
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision import scene as scene_module
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.scene import QUIET_S, DartsPulled, Event, NewDart, Phase, Scene

SERIES = Path(__file__).resolve().parents[1] / "data" / "series"
VALUES = (0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0.0)
EMPTY_LABEL = "empty"
# So lange stehen leere Scheibe und erstes Bild vor der Serie, länger als jede Ruhezeit
INTRO_S = 1.0
# Serien gleichzeitig, jede hält gut 1 GB Bilder im Speicher
JOBS = 4

RIGHT, WRONG, DOUBLE, MISSED, GHOST = "richtig", "falsch", "doppelt", "übersehen", "ohne Wurf"
VERDICTS = (RIGHT, WRONG, DOUBLE, MISSED, GHOST)

Calibrations = Mapping[str, Calibration]


@dataclass(frozen=True)
class Series:
    folder: Path
    calibrations: Calibrations
    times: Mapping[str, Sequence[float]]
    expected: str | None  # None: kein neuer Dart

    @property
    def count(self) -> int:
        return len(next(iter(self.times.values())))


@dataclass(frozen=True)
class Reading:
    """Was eine Ruhezeit aus einer Serie liest."""

    events: tuple[str, ...]
    darts: tuple[str, ...]  # Felder der Treffer
    delay: float | None  # erste Bewegung bis erster Treffer, ohne Rechenzeit

    def verdict(self, expected: str | None) -> str:
        if expected is None:
            return GHOST if self.darts else RIGHT
        if not self.darts:
            return MISSED
        if len(self.darts) > 1:
            return DOUBLE
        return RIGHT if self.darts[0] == expected else WRONG

    def __str__(self) -> str:
        return ", ".join(self.events) or "nichts"


def load_series(folder: Path) -> Series:
    """Prüft auch, ob alle Bilder da sind, gelesen werden sie erst beim Abspielen."""
    calibrations = {n: c for n, (_, c) in storage.load_calibrations(folder).items()}
    try:
        meta = json.loads((folder / META_FILE).read_text(encoding="utf-8"))
        times, expected = meta["times"], meta["expected"]
        counts = {len(times[name]) for name in calibrations}
        valid = (
            set(times) == set(calibrations)
            and len(counts) == 1
            and min(counts) > 0
            and all(isinstance(t, int | float) for values in times.values() for t in values)
            and (expected is None or isinstance(expected, str))
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RecordingError(f"{folder}: times oder expected fehlt in {META_FILE}.") from error
    if not valid:
        raise RecordingError(f"{folder}: times oder expected in {META_FILE} passt nicht.")
    count = counts.pop()
    for name in calibrations:
        wanted = {f"{name}-{label}.png" for label in (EMPTY_LABEL, *_labels(count))}
        found = {path.name for path in folder.glob(f"{name}-*.png")}
        if found != wanted:
            differing = ", ".join(sorted(found ^ wanted)[:3])
            raise RecordingError(
                f"{folder}: Bilder passen nicht zu times ({count} je Kamera): {differing}"
            )
    return Series(folder, calibrations, times, expected)


def _labels(count: int) -> list[str]:
    return [f"{number:04}" for number in range(1, count + 1)]


def _load_images(series: Series) -> list[dict]:
    """Leere Scheibe und alle Bildsätze, je Serie nur einmal gelesen."""

    def load(label: str) -> dict:
        frames = ReplaySource(series.folder, label).read().frames
        return {f.camera: f.image for f in frames}

    with ThreadPoolExecutor() as pool:
        return list(pool.map(load, (EMPTY_LABEL, *_labels(series.count))))


@contextlib.contextmanager
def _quiet_time(seconds: float) -> Iterator[None]:
    previous = scene_module.QUIET_S
    scene_module.QUIET_S = seconds
    try:
        yield
    finally:
        scene_module.QUIET_S = previous


def _frames(images: dict, times: Mapping[str, float]) -> FrameSet:
    return FrameSet(tuple(Frame(name, image, times[name]) for name, image in images.items()))


def _introduce(scene: Scene, empty: dict, first: dict, start: float) -> None:
    """Leere Scheibe, dann das erste Bild: darin steckende Darts sind schon bekannt."""
    for images, begin in ((empty, start - 4 * INTRO_S), (first, start - 2 * INTRO_S)):
        for now in (begin, begin + INTRO_S):
            event = scene.update(_frames(images, dict.fromkeys(images, now)))
    if event:
        scene.occupy()


def _describe(event: Event) -> tuple[str, str | None]:
    """Text zum Vergleichen, bei einem Treffer dazu das Feld."""
    if isinstance(event, DartsPulled):
        return "Darts gezogen", None
    if not isinstance(event, NewDart):
        return "unerkannt", None
    field = score_at(event.hit.point).label if event.hit else "?"
    status = event.hit.confidence.value if event.hit else "unklar"
    return f"{field} {status}", field


def play(series: Series, images: list[dict], quiet_s: float) -> Reading:
    empty, *frames = images
    times = [{name: t[i] for name, t in series.times.items()} for i in range(series.count)]
    events, darts = [], []
    moved_at = delay = None
    with _quiet_time(quiet_s):
        # Wie live mit Referenzbildern, sonst wird eine Hand nicht als Verdeckung erkannt
        scene = Scene(series.calibrations, empty)
        _introduce(scene, empty, frames[0], min(times[0].values()))
        for current, stamps in zip(frames, times, strict=True):
            event = scene.update(_frames(current, stamps))
            now = max(stamps.values())
            if moved_at is None and scene.phase is Phase.MOTION:
                moved_at = now
            if not event:
                continue
            text, field = _describe(event)
            events.append(text)
            if field:
                darts.append(field)
                if delay is None and moved_at is not None:
                    delay = now - moved_at
    return Reading(tuple(events), tuple(darts), delay)


def _compare(series: Series, values: Sequence[float]) -> dict[float, Reading]:
    try:
        images = _load_images(series)
    except CameraError as error:
        raise RecordingError(f"{series.folder}: {error}") from error
    return {value: play(series, images, value) for value in values}


def compare(series: Sequence[Series], values: Sequence[float]) -> list[dict[float, Reading]]:
    """Je Serie ein Prozess, darin eine Ruhezeit nach der anderen."""
    with ProcessPoolExecutor(min(JOBS, len(series))) as pool:
        futures = {pool.submit(_compare, s, values): s for s in series}
        for number, future in enumerate(as_completed(futures), start=1):
            name = futures[future].folder.name
            print(f"[{number}/{len(series)}] {name}", file=sys.stderr, flush=True)
            if future.exception():
                pool.shutdown(cancel_futures=True)
                raise future.exception()
        return [future.result() for future in futures]


def _seconds(value: float) -> str:
    return f"{value:.2f}".replace(".", ",") + " s"


def smallest_safe(values: Sequence[float], unsafe: set[float]) -> float:
    """Von 0,3 s abwärts bis vor den ersten unsicheren Wert."""
    safe = QUIET_S
    for value in sorted(values, reverse=True):
        if value in unsafe:
            break
        safe = value
    return safe


def report(results: Sequence[tuple[Series, Mapping[float, Reading]]], values) -> str:
    # Auch mit 0,3 s falsch gelesene Serien sagen nichts über kürzere Werte
    excluded = {
        series.folder.name
        for series, readings in results
        if readings[QUIET_S].verdict(series.expected) != RIGHT
    }
    lines = [
        f"{len(results)} Serien, Zeit von der ersten Bewegung bis zum Treffer ohne Rechenzeit",
        "",
        "Ruhezeit" + "".join(f"{v:>11}" for v in VERDICTS) + "     Median    längste",
    ]
    for value in values:
        verdicts = [readings[value].verdict(s.expected) for s, readings in results]
        delays = [r[value].delay for s, r in results if s.expected and r[value].delay is not None]
        timing = (
            f"{_seconds(statistics.median(delays)):>11}{_seconds(max(delays)):>11}"
            if delays
            else f"{'-':>11}{'-':>11}"
        )
        counts = "".join(f"{verdicts.count(v):>11}" for v in VERDICTS)
        lines.append(f"{_seconds(value):<8}{counts}{timing}")

    if excluded:
        lines += ["", "Auch mit 0,30 s falsch, zählen nicht gegen kürzere Werte:"]
        for series, readings in results:
            if series.folder.name in excluded:
                lines.append(
                    f"  {series.folder.name}  Soll {series.expected or 'kein Dart'}: "
                    f"{readings[QUIET_S].verdict(series.expected)} ({readings[QUIET_S]})"
                )

    unsafe, deviations = set(), []
    for value in values:
        for series, readings in results:
            if readings[value].events == readings[QUIET_S].events:
                continue
            if series.folder.name in excluded:
                note = " [zählt nicht]"
            else:
                note = ""
                unsafe.add(value)
            deviations.append(
                f"  {_seconds(value)}  {series.folder.name}  "
                f"Soll {series.expected or 'kein Dart'}: {readings[value]} | "
                f"0,30 s: {readings[QUIET_S]}{note}"
            )
    lines += ["", "Abweichungen von 0,30 s:", *(deviations or ["  keine"]), ""]

    if len(excluded) == len(results):
        lines.append("Keine Serie mit 0,30 s richtig gelesen, es bleibt bei 0,30 s.")
    else:
        safe = smallest_safe(values, unsafe)
        if safe == QUIET_S:
            lines.append("Kein kürzerer Wert liest wie 0,30 s, es bleibt bei 0,30 s.")
        else:
            lines.append(
                f"Kleinster Wert, der keinen Wurf anders liest als 0,30 s: {_seconds(safe)}"
            )
    return "\n".join(lines)


def _value(text: str) -> float:
    value = float(text.replace(",", "."))
    if not 0 <= value <= QUIET_S:
        raise argparse.ArgumentTypeError(f"{text} liegt nicht zwischen 0 und {QUIET_S}")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ruhezeiten an Bildserien vergleichen")
    parser.add_argument("--series", type=Path, default=SERIES, help="Ordner der Bildserien")
    parser.add_argument(
        "--values", type=_value, nargs="+", default=VALUES, help="Ruhezeiten in Sekunden"
    )
    args = parser.parse_args(argv)
    # 0,3 s ist immer dabei, damit wird verglichen
    values = sorted({QUIET_S, *args.values}, reverse=True)
    folders = sorted(p for p in args.series.glob("*") if p.is_dir() and not p.name.startswith("."))
    if not folders:
        print(f"Fehler: keine Bildserien in {args.series}", file=sys.stderr)
        return 1
    loaded, broken = [], []
    for folder in folders:
        try:
            loaded.append(load_series(folder))
        except CameraError as error:
            broken.append(str(error))
    if broken:
        for message in broken:
            print(f"Fehler: {message}", file=sys.stderr)
        return 1
    try:
        readings = compare(loaded, values)
    except CameraError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    print(report(list(zip(loaded, readings, strict=True)), values))
    return 0


if __name__ == "__main__":
    sys.exit(main())
