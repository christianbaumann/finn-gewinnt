"""Verfolgt die Szene: ruhig, Bewegung, Hand im Bild, neuer Dart, Darts gezogen.

Verglichen wird nur innerhalb der Scheibe. Ausgewertet wird erst, wenn sie ruhig ist.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from enum import Enum

import cv2
import numpy as np

from finn_gewinnt.cameras.source import FrameSet
from finn_gewinnt.domain import board
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.vision.calibration import Calibration, ImageLine, align
from finn_gewinnt.vision.dart_axis import (
    DIFF_THRESHOLD,
    MAX_CHANGED_SHARE,
    change_mask,
    disc_mask,
    find_dart_axis,
    relit,
)
from finn_gewinnt.vision.locate import Hit, locate

# So lange ohne Bewegung, bis ausgewertet wird
QUIET_S = 0.3
# Veränderte Pixel zum vorigen Bild, ab denen eine Kamera Bewegung sieht
MOTION_PX = 150
# Weniger veränderte Pixel zum Vergleichsbild sind Rauschen oder Licht
MIN_CHANGE_PX = 250
# Toleranz zum Bild der leeren Scheibe: Einstichlöcher, Licht. Ein Dart liegt darüber.
MAX_EMPTY_CHANGE_PX = 1000
# Anteil der Scheibe: Darts bleiben unter 0,06, darüber ist es eine Hand
HAND_SHARE = 0.08
# Bleibt eine so große Änderung liegen, ist es anderes Licht und keine Hand
ADOPT_S = 5.0
# Anteil der Änderung, der wieder der leeren Scheibe gleicht: neu unter 0,3, gezogen über 0,7
REMOVAL_SHARE = 0.5
# So oft wird in Ruhe geprüft, ob eine Kamera verrutscht ist, nach Bewegung sofort
CHECK_S = 1.0
# Mit weniger Kameras gibt es keinen Treffer, das Vergleichsbild bleibt dann unberührt
MIN_CAMERAS = 2
# Zweiter Versuch für Kameras, die den Dart wegen geringen Kontrasts nicht sehen
RETRY_DIFF_THRESHOLD = 20
# Rückt nur ein steckender Dart, kommt etwa so viel hinzu, wie frei wird (gemessen 1,0).
# Bei den echten Würfen mit neuem Dart ist es mindestens doppelt so viel.
MAX_MOVED_GROWTH = 1.4
# Weniger frei gewordene Pixel sind Rauschen, gerückte Darts gaben mindestens 736 frei
MIN_MOVED_FREED_PX = 500

Images = Mapping[str, np.ndarray]


class Phase(Enum):
    QUIET = "ruhig"
    MOTION = "Bewegung"
    HAND = "Hand im Bild"


@dataclass(frozen=True)
class Shot:
    """Bilder vor und nach einem Einstich."""

    before: Images
    after: Images
    empty: Images  # leere Scheibe dieser Aufnahme
    changed: tuple[str, ...]  # ausgewertete, also alle nicht ausgeschlossenen Kameras


@dataclass(frozen=True)
class Recognition:
    hit: Hit | None
    axes: Mapping[str, ImageLine]


def recognize(
    before: Images,
    after: Images,
    empty: Images | None,
    calibrations: Mapping[str, Calibration],
    changed: Iterable[str],
) -> Recognition:
    """Gleich für laufende und gespeicherte Bilder.

    Kameras ohne Achse werden empfindlicher noch einmal durchsucht. Ergibt das einen Treffer,
    ist er höchstens "knapp", sonst bleibt es beim ersten Ergebnis.
    Hat sich nur ein steckender Dart bewegt, gibt es weder Achsen noch Treffer.
    """
    changed = list(changed)
    if empty and _only_moved(before, after, empty, calibrations, changed):
        return Recognition(None, {})

    def search(names: Iterable[str], threshold: int) -> dict[str, ImageLine]:
        found = {}
        for name in names:
            stuck = empty[name] if empty else None
            axis = find_dart_axis(before[name], after[name], calibrations[name], stuck, threshold)
            if axis:
                found[name] = axis
        return found

    axes = search(changed, DIFF_THRESHOLD)
    added = search([name for name in changed if name not in axes], RETRY_DIFF_THRESHOLD)
    if added:
        # In der Reihenfolge der Kameras, wie beim ersten Versuch
        both = axes | added
        merged = {name: both[name] for name in changed if name in both}
        hit = _hit(merged, calibrations)
        if hit:
            return Recognition(replace(hit, confidence=Confidence.CLOSE), merged)
    return Recognition(_hit(axes, calibrations), axes)


def _only_moved(
    before: Images,
    after: Images,
    empty: Images,
    calibrations: Mapping[str, Calibration],
    changed: Iterable[str],
) -> bool:
    """Ein neuer Dart belegt über alle Kameras mehr Bildfläche, ein gerückter nur eine andere."""
    freed = added = 0
    for name in changed:
        same = cv2.inRange(cv2.absdiff(before[name], after[name]), (0, 0, 0), (DIFF_THRESHOLD,) * 3)
        # Ohne einzelne Rauschpunkte, die den Ausschnitt aufblähen
        differs = cv2.morphologyEx(cv2.bitwise_not(same), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        disc = disc_mask(calibrations[name], board.BOARD_RADIUS)
        x, y, width, height = cv2.boundingRect(differs)
        # Ein schwarzes oder verdecktes Bild gäbe alle steckenden Darts frei
        if not width or differs[disc].mean() / 255 > MAX_CHANGED_SHARE:
            continue
        # Nur dort kann etwas frei werden oder hinzukommen, das ganze Bild wäre viel langsamer
        area = np.s_[y : y + height, x : x + width]
        old, new = (
            change_mask(relit(empty[name], image, disc)[area], image[area]).astype(bool)
            for image in (before[name], after[name])
        )
        # Nur Flecken, die auf die Scheibe reichen: daneben bewegt sich auch der Hintergrund
        _, labels = cv2.connectedComponents((old | new).astype(np.uint8))
        on_board = np.isin(labels, np.unique(labels[disc[area] & (old | new)]))
        freed += np.count_nonzero(old & ~new & on_board)
        added += np.count_nonzero(new & ~old & on_board)
    return freed >= MIN_MOVED_FREED_PX and added < MAX_MOVED_GROWTH * freed


def _hit(axes: Mapping[str, ImageLine], calibrations: Mapping[str, Calibration]) -> Hit | None:
    return locate(
        [calibrations[name].to_board(axis) for name, axis in axes.items()],
        [calibrations[name].camera_position() for name in axes],
    )


@dataclass(frozen=True)
class NewDart:
    hit: Hit | None
    axes: Mapping[str, ImageLine]
    shot: Shot


@dataclass(frozen=True)
class Unrecognized:
    """Etwas Neues ohne Dartachse, etwa ein übersehener Dart."""

    shot: Shot


@dataclass(frozen=True)
class DartsPulled:
    pass


Event = NewDart | Unrecognized | DartsPulled


class Scene:
    """Die Scheibe muss beim ersten Bild leer sein.

    Mit den Kalibrierbildern `references` werden verrutschte Kameras erkannt und nicht ausgewertet.
    Schwarze Kameras (`black`) werden ebenfalls nicht ausgewertet, nach ihrer Rückkehr erst
    wieder ab der nächsten leeren Scheibe.
    """

    def __init__(self, calibrations: Mapping[str, Calibration], references: Images | None = None):
        self._calibrations = dict(calibrations)
        self._references = dict(references or {})
        self.moved: frozenset[str] = frozenset()
        # Kameras, deren aktuelles Bild nur schwarz ist
        self.black: frozenset[str] = frozenset()
        # Schwarze und zurückgekehrte, deren Vergleichs- und Leerbild noch schwarz sind
        self._blank: frozenset[str] = frozenset()
        self._next_check = 0.0
        # Seit wann eine Kamera die Scheibe nicht wiedererkennt
        self._lost_since: dict[str, float] = {}
        self._obstructed = False
        self._discs, self._areas = {}, {}
        for name, calibration in self._calibrations.items():
            mask = disc_mask(calibration, board.BOARD_RADIUS)
            rows, cols = np.nonzero(mask)
            area = np.s_[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]
            self._areas[name] = area
            self._discs[name] = mask[area]
        self.phase = Phase.MOTION
        self._previous: Images | None = None
        self._reference: Images | None = None
        # Bilder der leeren Scheibe, das letzte wird laufend nachgeführt
        self._empties: list[Images] = []
        # Erste leere Scheibe der Aufnahme, weiter darf sich die nachgeführte nicht entfernen
        self._anchor: Images = {}
        self._still_since = 0.0
        self._occupied = False
        self._rebase_pending = False

    def _changes(
        self, before: Images, after: Images, skip: frozenset[str] | None = None
    ) -> dict[str, np.ndarray]:
        skip = self.moved | self._blank if skip is None else skip
        return {
            name: change_mask(before[name][area], after[name][area]).astype(bool)
            & self._discs[name]
            for name, area in self._areas.items()
            if name not in skip and name in before and name in after
        }

    def _check_cameras(self, images: Images, now: float) -> None:
        """Verschoben gilt sofort. Nicht wiedererkannt kann eine Hand sein und gilt erst,
        wenn es bleibt.
        """
        if now < self._next_check:
            return
        self._next_check = now + CHECK_S
        moved, self._obstructed = set(), False
        for name, reference in self._references.items():
            if name in self.black:
                self._lost_since.pop(name, None)
                continue
            found = align(reference, images[name], self._calibrations[name])
            if found.matches:
                self._lost_since.pop(name, None)
                if found.moved:
                    moved.add(name)
            elif name in self.moved or now - self._lost_since.setdefault(name, now) >= ADOPT_S:
                moved.add(name)
            else:
                self._obstructed = True
        self.moved = frozenset(moved)

    def _differs(self, before: Images, after: Images, limit: int) -> bool:
        return any(mask.sum() >= limit for mask in self._changes(before, after).values())

    def _relit(self, empty: Images, images: Images) -> Images:
        """Leere Scheibe in der Helligkeit des aktuellen Bilds."""
        result = {}
        for name, area in self._areas.items():
            if name not in empty:
                continue
            result[name] = np.zeros_like(empty[name])
            result[name][area] = relit(empty[name][area], images[name][area], self._discs[name])
        return result

    def _looks_like(
        self,
        empty: Images,
        images: Images,
        limit: int = MAX_EMPTY_CHANGE_PX,
        skip: frozenset[str] | None = None,
    ) -> bool:
        changes = self._changes(self._relit(empty, images), images, skip)
        return bool(changes) and all(mask.sum() < limit for mask in changes.values())

    def _nothing_added(self, images: Images) -> bool:
        """Gleicht jede Kamera, die ein Bild liefert, der zuletzt gesehenen leeren Scheibe?

        Strenger als `_looks_like`: ein Dart in nur einer Kamera kann darunter liegen.
        Ohne ein früheres Bild gilt die Scheibe als leer.
        """
        if not self._empties:
            return True
        seen = {name: image for name, image in self._empties[-1].items() if image.max() > 0}
        skip = self.moved | self.black
        return not seen.keys() - skip or self._looks_like(seen, images, MIN_CHANGE_PX, skip)

    def update(self, frames: FrameSet) -> Event | None:
        images = {frame.camera: frame.image for frame in frames.frames}
        now = max(frame.timestamp for frame in frames.frames)
        previous, self._previous = self._previous, images
        self.black = frozenset(name for name, image in images.items() if image.max() == 0)
        self._blank |= self.black
        # Auch ausgeschlossene Kameras zählen: sie können gerade angestoßen werden
        if previous is None or any(
            mask.sum() >= MOTION_PX
            for mask in self._changes(previous, images, frozenset()).values()
        ):
            self._still_since = now
            self._next_check = now
            self._lost_since.clear()
            self.phase = Phase.MOTION
            return None
        if now - self._still_since < QUIET_S:
            return None
        self._check_cameras(images, now)
        if self._obstructed:
            self.phase = Phase.HAND
            return None
        skip = self.moved | self._blank
        if skip and len(self._areas) - len(skip) < MIN_CAMERAS:
            # Ohne Auswertung kommt kein Ziehen, das die zurückgekehrten Kameras aufnimmt
            if not self._occupied and self._nothing_added(images):
                self._readmit(images)
            self.phase = Phase.QUIET
            return None
        if self._reference is None:
            self._reference, self._empties, self._anchor = images, [images], images
        return self._evaluate(images, now)

    def _evaluate(self, images: Images, now: float) -> Event | None:
        changes = self._changes(self._reference, images)
        counts = {name: int(mask.sum()) for name, mask in changes.items()}
        self.phase = Phase.QUIET
        if max(counts.values()) < MIN_CHANGE_PX:
            self._follow(images)
            return None
        if self._is_empty_again(images, changes):
            pulled = self._occupied
            self._start_empty(images, pulled)
            return DartsPulled() if pulled else None
        if any(counts[n] > HAND_SHARE * self._discs[n].sum() for n in counts):
            self.phase = Phase.HAND
            if now - self._still_since >= ADOPT_S:
                self._adopt(images)
            return None
        if self._rebase_pending:
            self._rebase(images)
            return None
        removal = self._is_removal(images, changes)
        before, self._reference = self._reference, images
        if removal:
            # Ein Rest nach dem Ziehen ist weg: wieder ein frisches Leerbild
            if not self._occupied and self._looks_like(self._empties[0], images, MIN_CHANGE_PX):
                self._start_empty(images, pulled=True)
            return None
        # Auch Kameras ohne Änderung in der Scheibe: dort kann der Dart darüber hinausragen
        return self._new_dart(before, images, list(counts))

    def _follow(self, images: Images) -> None:
        """Nichts Neues: Vergleichsbild und leere Scheibe gehen mit dem Licht mit."""
        self._reference = images
        if self._rebase_pending:
            self._rebase(images)
        elif not self._occupied and self._only_light_changed(images):
            self._readmit(images)
            self._empties = [self._empties[0], images]

    def _only_light_changed(self, images: Images) -> bool:
        """Gegenüber der letzten und der ersten leeren Scheibe, sonst gälte ein Dart als leer.

        Randdarts liegen einzeln unter der Schwelle und wanderten sonst nacheinander hinein.
        """
        return not self._differs(self._empties[-1], images, MIN_CHANGE_PX) and self._looks_like(
            self._anchor, images, MIN_CHANGE_PX
        )

    def _is_empty_again(self, images: Images, changes: Mapping[str, np.ndarray]) -> bool:
        """Sind die Darts gezogen oder ist das Hindernis wieder weg?

        Randdarts ändern so wenig, dass Ähnlichkeit allein nicht reicht.
        """
        return any(
            (self._occupied or not self._looks_like(empty, self._reference))
            and self._looks_like(empty, images)
            and self._returns_to(empty, images, changes)
            for empty in self._empties
        )

    def _readmit(self, images: Images) -> None:
        """Zurückgekehrte Kameras bekommen neue Vergleichs- und Leerbilder."""
        back = {name: images[name] for name in self._blank - self.black}
        if self._reference is not None:
            self._reference = {**self._reference, **back}
        if self._empties:
            *older, last = self._empties
            older = [self._complete(empty, back, images) for empty in older]
            self._empties = [*older, {**last, **back}]
            self._anchor = self._complete(self._anchor, back, images)
        self._blank = self.black

    def _complete(self, empty: Images, back: Images, images: Images) -> Images:
        """Ältere leere Scheibe: fehlende Bilder nur ergänzen, wenn jetzt nichts steckt.

        Nach `next_turn` mit steckenden Darts fehlt die Kamera in diesem Vergleich.
        """
        missing = {n for n in back if n not in empty or empty[n].max() == 0}
        if self._looks_like(empty, images, MIN_CHANGE_PX):
            return {**empty, **{name: back[name] for name in missing}}
        return {name: image for name, image in empty.items() if name not in missing}

    def _start_empty(self, images: Images, pulled: bool) -> None:
        # Nach dem Ziehen können noch Randdarts stecken: ihr Ziehen zeigt nur eine frühere leere
        older = [e for e in self._empties[:1] if pulled and self._looks_like(e, images)]
        self._reference, self._empties, self._anchor = images, [*older, images], images
        self._occupied = self._rebase_pending = False
        self._readmit(images)

    def _adopt(self, images: Images) -> None:
        """Anderes Licht oder eine ruhende Hand, die bisherige leere Scheibe bleibt bekannt."""
        self._reference = images
        if not self._occupied:
            self._empties, self._anchor = [self._empties[0], images], images

    def _rebase(self, images: Images) -> None:
        self._reference = images
        self._empties, self._anchor = [self._empties[0], images], images
        self._occupied = self._rebase_pending = False
        self._readmit(images)

    def _is_removal(self, images: Images, changes: Mapping[str, np.ndarray]) -> bool:
        """Sieht das Veränderte wieder aus wie eine leere Scheibe?"""
        return any(self._returns_to(empty, images, changes) for empty in self._empties)

    def _returns_to(self, empty: Images, images: Images, changes: Mapping[str, np.ndarray]) -> bool:
        """Sieht das Veränderte wieder aus wie diese leere Scheibe?"""
        off_empty = self._changes(self._relit(empty, images), images)
        total = sum(changes[name].sum() for name in off_empty)
        restored = sum((changes[name] & ~off).sum() for name, off in off_empty.items())
        return restored > REMOVAL_SHARE * total

    def _new_dart(
        self, before: Images, after: Images, changed: list[str]
    ) -> NewDart | Unrecognized:
        empty = self._empties[-1]
        found = recognize(before, after, empty, self._calibrations, changed)
        shot = Shot(before, after, empty, tuple(changed))
        if not found.axes:
            return Unrecognized(shot)
        self._occupied = True
        return NewDart(found.hit, found.axes, shot)

    def occupy(self) -> None:
        """Ein übersehener Dart steckt, auch sein Ziehen beendet die Aufnahme."""
        self._occupied = True

    def next_turn(self) -> None:
        """Von Hand: das aktuelle Bild gilt als Ausgangsstand.

        Mit Hand oder Bewegung im Bild erst das nächste ruhige.
        """
        if self._reference is None:
            return
        if self.phase is Phase.QUIET:
            self._rebase(self._previous)
        else:
            self._rebase_pending = True
