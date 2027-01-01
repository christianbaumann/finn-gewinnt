"""Geführte Aufnahme der Testwürfe als Bildpaare unter tests/fixtures/dart-NN/.

Bildliche Anleitung: docs/testwuerfe/index.html
"""

import json
import re
import shutil
import sys
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import CameraError, FrameSet
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.locate import Hit
from finn_gewinnt.vision.scene import Recognition, recognize

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
CALIBRATION = ROOT / "data" / "calibration"
GUIDE = ROOT / "docs" / "testwuerfe" / "index.html"
LABEL = re.compile(r"BULL|25|0|[DT]?(20|1[0-9]|[1-9])")

BOLD, GREEN, RED = "1", "32", "31"


@dataclass(frozen=True)
class Aim:
    field: str
    radius: float  # mm
    degrees: float  # im Uhrzeigersinn ab der 20


@dataclass(frozen=True)
class Turn:
    title: str
    before: str
    darts: tuple[Aim, ...]


PULL = "Alle Darts ziehen, Hand weg."
PLAN = (
    Turn(
        "Double-Ring",
        "Scheibe leer, Hand weg. Licht wie gewohnt.",
        (Aim("D20", 165, 0), Aim("D6", 165, 90), Aim("D3", 165, 180)),
    ),
    Turn("Mitte", PULL, (Aim("BULL", 0, 0), Aim("25", 12, 90), Aim("D11", 165, 270))),
    Turn(
        "Eng steckend",
        f"{PULL} Die 3 Darts so dicht wie möglich nebeneinander.",
        (Aim("T20", 102, -5), Aim("T20", 102, 0), Aim("T20", 102, 5)),
    ),
    Turn(
        "Anderes Licht",
        f"{PULL} Dann das Licht ändern (Lampe an oder aus, Rollladen).",
        (Aim("14", 134, 288), Aim("T11", 102, 270), Aim("D15", 165, 126)),
    ),
)


def describe(field: str) -> str:
    if field == "BULL":
        return "roter Punkt in der Mitte"
    if field == "25":
        return "grüner Ring um das Bull"
    if field.startswith("D"):
        return f"äußerer schmaler Ring, Segment {field[1:]}"
    if field.startswith("T"):
        return f"innerer schmaler Ring, Segment {field[1:]}"
    return f"breites Feld der {field}, zwischen den beiden schmalen Ringen"


def _color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() else text


def _folder(fixtures: Path, number: int) -> Path:
    return fixtures / f"dart-{number:02}"


def _recorded(fixtures: Path, number: int) -> bool:
    return (_folder(fixtures, number) / "meta.json").exists()


def _images(frames: FrameSet) -> dict:
    return {f.camera: f.image for f in frames.frames}


def _cropped(frames: FrameSet, reference: dict) -> dict:
    """Das Kalibrierbild ist außerhalb des Zuschnitts schwarz, sonst gälte das als Änderung."""
    return {n: np.where(reference[n] > 0, image, 0) for n, image in _images(frames).items()}


def _recognize(before: dict, after: dict, calibrations: dict) -> Recognition:
    """Wie live, nur ohne Bild der leeren Scheibe."""
    matrices = {name: calibration for name, (_, calibration) in calibrations.items()}
    return recognize(before, after, None, matrices, after)


def evaluate(folder: Path) -> tuple[str, str, Hit | None]:
    """Sollfeld, erkanntes Feld und Treffer eines gespeicherten Wurfs."""
    expected = json.loads((folder / "meta.json").read_text(encoding="utf-8"))["expected"]
    before = _images(ReplaySource(folder, "before").read())
    after = _images(ReplaySource(folder, "after").read())
    hit = _recognize(before, after, storage.load_calibrations(folder)).hit
    return expected, score_at(hit.point).label if hit else "unklar", hit


def _report(folder: Path) -> str:
    expected, found, hit = evaluate(folder)
    detail = f" ({hit.confidence.value}, {hit.cameras} Kameras)" if hit else ""
    verdict = _color("richtig", GREEN) if found == expected else _color("FALSCH", RED)
    hint = "" if hit else "\n  Steckt der Dart und ist die Hand weg? Sonst z."
    return f"  Erkannt: {found}{detail}  {verdict}{hint}"


def read_empty_board(
    read: Callable[[], FrameSet],
    reference: dict,
    calibrations: dict[str, tuple[str, Calibration]],
    ask: Callable[[str], str],
) -> FrameSet | None:
    """Bild der leeren Scheibe, None nach q. Vergessene Darts machen die Aufnahme unbrauchbar."""
    frames = read()
    while len(_recognize(reference, _cropped(frames, reference), calibrations).axes) >= 2:
        answer = ask("  Scheibe sieht nicht leer aus. Darts ziehen, Enter (t = trotzdem): ")
        if answer.strip().lower() == "q":
            return None
        if answer.strip().lower() == "t":
            break
        frames = read()
    return frames


def record(
    read: Callable[[], FrameSet],
    calibrations: dict[str, tuple[str, Calibration]],
    fixtures: Path,
    plan: tuple[Turn, ...] = PLAN,
    ask: Callable[[str], str] = input,
    show: Callable[[str], None] = print,
    empty: dict | None = None,
) -> None:
    ids = {name: unique_id for name, (unique_id, _) in calibrations.items()}
    matrices = {name: calibration for name, (_, calibration) in calibrations.items()}
    total = sum(len(turn.darts) for turn in plan)
    first = 1
    for turn_number, turn in enumerate(plan, start=1):
        numbers = range(first, first + len(turn.darts))
        first = numbers.stop
        number = next((n for n in numbers if not _recorded(fixtures, n)), None)
        if number is None:
            continue
        title = f"Aufnahme {turn_number} von {len(plan)}: {turn.title}"
        show("\n" + _color(title, BOLD))
        if number > numbers.start:
            stuck = ", ".join(
                turn.darts[n - numbers.start].field for n in range(numbers.start, number)
            )
            answer = ask(f"  In der Scheibe stecken lassen: {stuck}. Hand weg, dann Enter: ")
        else:
            answer = ask(f"  {turn.before} Dann Enter: ")
        if answer.strip().lower() == "q":
            return
        if empty and number == numbers.start:
            before = read_empty_board(read, empty, calibrations, ask)
            if before is None:
                return
        else:
            before = read()
        history = []
        while True:
            finished = number == numbers.stop
            if finished:
                text = ask("\nAufnahme fertig. Enter = weiter, z = letzten Wurf wiederholen: ")
            else:
                aim = turn.darts[number - numbers.start]
                show(
                    f"\nWurf {number} von {total}: Dart in {_color(aim.field, BOLD)} stecken"
                    f" ({describe(aim.field)})"
                )
                text = ask("  Hand weg, dann Enter: ")
            text = text.strip().upper()
            if text == "Q":
                return
            if text == "Z":
                if history:
                    number -= 1
                    before = history.pop()
                    shutil.rmtree(_folder(fixtures, number))
                    show(f"  Wurf {number} verworfen. Diesen Dart neu stecken.")
                else:
                    show("  Zurück geht nur innerhalb der Aufnahme.")
                continue
            if finished:
                break
            if text and not LABEL.fullmatch(text):
                show("  Nicht verstanden. Enter, Feld (20, D16, T19, 25, BULL, 0), z oder q.")
                continue
            after = read()
            if not text and not _recognize(_images(before), _images(after), calibrations).axes:
                show("  Kein neuer Dart zu sehen, nichts gespeichert. Dart stecken, dann Enter.")
                continue
            folder = _folder(fixtures, number)
            storage.save_frames(before, folder, "before", ids, matrices)
            storage.save_frames(after, folder, "after", ids, matrices)
            meta_path = folder / "meta.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["expected"] = text or aim.field
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            show(_report(folder))
            history.append(before)
            before = after
            number += 1
    results = [
        evaluate(_folder(fixtures, n))[:2] for n in range(1, total + 1) if _recorded(fixtures, n)
    ]
    right = sum(expected == found for expected, found in results)
    show(_color(f"\nFertig: {right} von {len(results)} richtig erkannt.", BOLD))


INTRO = """
Je Wurf: Dart von Hand stecken, Hand weg, Enter.
Anderes Feld getroffen als verlangt: statt Enter das Feld tippen, z. B. D16.
z = letzten Wurf wiederholen, q = aufhören (später geht es an derselben Stelle weiter).
Kameras und Scheibe seit dem Kalibrieren nicht bewegen."""


def main() -> int:
    try:
        calibrations = storage.load_calibrations(CALIBRATION)
        ids = [calibrations[name][0] for name in sorted(calibrations)]
        selected = live.select_cameras(live.list_cameras(), ids)
        webbrowser.open(GUIDE.as_uri())
        print(INTRO)
        with live.LiveCameras([c.index for c in selected]) as cameras:
            empty = _images(ReplaySource(CALIBRATION, "empty").read())
            record(cameras.read, calibrations, FIXTURES, empty=empty)
    except CameraError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
