"""Trefferquote: geprüfte Aufnahmen neu erkennen und mit dem Soll vergleichen.

Soll ist `expected` je Dart, ohne diese Angabe das bestätigte Feld.
"""

import statistics
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.domain.board import boundary_distance, score_at
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.vision.locate import MIN_BOUNDARY_MM
from finn_gewinnt.vision.scene import QUIET_S, recognize

TARGET_SHARE = 0.95
TARGET_THROWS = 100
# Zweite Grenze für die Gruppen nach Abstand zur Feldgrenze
FAR_BOUNDARY_MM = 5.0


@dataclass(frozen=True)
class Throw:
    name: str  # Aufnahme und Nummer des Darts
    expected: str | None  # None: blieb unklar, zählt als falsch
    found: str | None
    confidence: Confidence
    cameras: int
    distance: float | None  # mm vom bestätigten Punkt zur Feldgrenze
    seconds: float | None  # None: ohne Bilder, nicht erkannt
    check: bool = False  # "bitte prüfen"
    available: int = 0  # auswertbare Kameras, 0: ohne Bilder

    @property
    def correct(self) -> bool:
        return self.found is not None and self.found == self.expected


@dataclass(frozen=True)
class Evaluation:
    throws: tuple[Throw, ...]
    bounces: int
    removed: int
    unverified: int  # Korrigierte oder geänderte Aufnahmen ohne Bestätigung
    invented: tuple[str, ...] = ()  # Treffer ohne Dart im Soll

    @property
    def right(self) -> int:
        return sum(t.correct for t in self.throws)

    @property
    def share(self) -> float:
        return self.right / len(self.throws)


def _recognized(folder: Path, dart: storage.SavedDart, calibrations: dict):
    """Treffer und Rechenzeit, ohne Bilder beides None."""
    if not (dart.before and dart.after):
        return None, None
    before, after, empty = (
        storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)
    )
    start = time.perf_counter()
    hit = recognize(before, after, empty, calibrations, dart.changed).hit
    return hit, time.perf_counter() - start


def _throws(
    folder: Path, name: str, dart: storage.SavedDart, calibrations: dict
) -> tuple[list[Throw], str | None]:
    """Je Soll-Feld ein Wurf, dazu das Feld eines erfundenen Treffers."""
    hit, seconds = _recognized(folder, dart, calibrations)
    found = score_at(hit.point).label if hit else None
    expected = (dart.field,) if dart.expected is None else dart.expected
    if not expected:
        return [], found
    # Der Treffer zählt beim passenden Soll, sonst als falsch beim ersten
    target = expected.index(found) if found in expected else 0
    throws = []
    for index, field in enumerate(expected):
        own = hit if index == target else None
        point = dart.point if index == target and field == dart.field else None
        throws.append(
            Throw(
                name,
                field,
                found if own else None,
                own.confidence if own else Confidence.UNCLEAR,
                own.cameras if own else 0,
                boundary_distance(point) if point else None,
                seconds if index == target else None,
                own.check if own else False,
                len(dart.changed),
            )
        )
    return throws, None


def evaluate(turns: Path) -> Evaluation:
    """Ohne `expected` zählen ergänzte Abpraller (nicht erkennbar) und gelöschte Treffer nicht
    als Wurf, unbestätigte Aufnahmen gar nicht.
    """
    throws, invented, bounces, removed, unverified = [], [], 0, 0, 0
    for meta in sorted(turns.glob("*/meta.json")):
        folder = meta.parent
        # Rest eines abgebrochenen Speicherns
        if folder.suffix == ".tmp":
            continue
        verified, darts = storage.load_turn(folder)
        if not verified and all(dart.expected is None for dart in darts):
            unverified += 1
            continue
        calibrations = {}
        if any(dart.before for dart in darts):
            saved = storage.load_calibrations(folder)
            calibrations = {name: c for name, (_, c) in saved.items()}
        for number, dart in enumerate(darts, start=1):
            if dart.expected is None:
                if not verified:
                    continue
                if dart.removed:
                    removed += 1
                    continue
                if dart.by_hand and dart.field == "0" and dart.point is None:
                    bounces += 1
                    continue
            name = f"{folder.name} Dart {number}"
            counted, extra = _throws(folder, name, dart, calibrations)
            throws += counted
            if extra:
                invented.append(f"{name}: {extra}")
    if not throws:
        raise RecordingError(f"Keine geprüften Würfe in {turns}.")
    return Evaluation(tuple(throws), bounces, removed, unverified, tuple(invented))


def _distance_group(distance: float | None) -> str:
    if distance is None:
        return "ohne Punkt"
    if distance < MIN_BOUNDARY_MM:
        return f"< {MIN_BOUNDARY_MM:g} mm"
    if distance < FAR_BOUNDARY_MM:
        return f"{MIN_BOUNDARY_MM:g} bis {FAR_BOUNDARY_MM:g} mm"
    return f">= {FAR_BOUNDARY_MM:g} mm"


GROUPS: tuple[tuple[str, Callable[[Throw], str]], ...] = (
    ("Status", lambda t: t.confidence.value),
    ("Kameras", lambda t: str(t.cameras)),
    ("Auswertbare Kameras", lambda t: str(t.available)),
    ("Abstand zur Feldgrenze", lambda t: _distance_group(t.distance)),
)


def _groups(throws: tuple[Throw, ...]) -> list[str]:
    lines = []
    for title, key in GROUPS:
        lines.append(f"\n{title} (falsch/gesamt)")
        for group in sorted({key(t) for t in throws}):
            members = [t for t in throws if key(t) == group]
            wrong = sum(not t.correct for t in members)
            lines.append(f"  {group:<12} {wrong}/{len(members)}")
    return lines


def _error(throw: Throw) -> str:
    distance = "-" if throw.distance is None else f"{throw.distance:.1f} mm"
    without_images = throw.seconds is None and not throw.available
    note = "ohne Bilder" if without_images else f"{throw.cameras} Kameras"
    hint = ", bitte prüfen" if throw.check else ""
    return (
        f"  {throw.name}: Soll {throw.expected or '?'}, erkannt {throw.found or '-'}"
        f" ({throw.confidence.value}, {note}, Grenze {distance}{hint})"
    )


def _hints(throws: tuple[Throw, ...]) -> str:
    hints = sum(t.check for t in throws)
    missed = sum(not (t.correct or t.check) for t in throws)
    needless = sum(t.correct and t.check for t in throws)
    return (
        f"Prüfhinweise: {hints}, Fehler ohne Hinweis: {missed},"
        f" unnötige Hinweise je 100 Darts: {100 * needless / len(throws):.1f}"
    )


def format_report(evaluation: Evaluation) -> str:
    throws = evaluation.throws
    if evaluation.share < TARGET_SHARE:
        verdict = "verfehlt"
    elif len(throws) < TARGET_THROWS:
        verdict = "vorläufig erreicht"
    else:
        verdict = "erreicht"
    lines = [
        f"Trefferquote: {evaluation.right}/{len(throws)} = {evaluation.share:.1%}"
        f" (Ziel {TARGET_SHARE:.0%}: {verdict})"
    ]
    if len(throws) < TARGET_THROWS:
        lines.append(f"Für die Abnahme fehlen {TARGET_THROWS - len(throws)} Würfe.")
    lines.append(
        f"Nicht gezählt: {evaluation.bounces} Abpraller, {evaluation.removed} gelöschte Treffer,"
        f" {evaluation.unverified} unbestätigte Aufnahmen"
    )
    seconds = [t.seconds for t in throws if t.seconds is not None]
    if seconds:
        lines.append(
            f"Bis zum Ergebnis je Dart ({QUIET_S:g} s Ruhe + Rechnen):"
            f" Median {QUIET_S + statistics.median(seconds):.2f} s,"
            f" max. {QUIET_S + max(seconds):.2f} s"
        )
    lines.append(_hints(throws))
    if evaluation.invented:
        names = ", ".join(evaluation.invented)
        lines.append(f"Erfundene Darts: {len(evaluation.invented)} ({names})")
    lines += _groups(throws)
    wrong = [_error(t) for t in throws if not t.correct]
    if wrong:
        lines += ["\nFehler", *wrong]
    return "\n".join(lines)
