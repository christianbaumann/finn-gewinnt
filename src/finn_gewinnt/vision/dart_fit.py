"""Zweite Messung des Einstichs: ein 3D-Dart, an alle Kamerabilder zugleich angepasst.

Der Umriss des Darts soll die Änderung zwischen Vorher- und Nachher-Bild decken. Die Suche
beginnt an den Achsen der Regeln und an einem groben Raster über die ganze Scheibe. Deckt die
beste Lage zu wenig, gibt es eine Enthaltung. Bleibt neben dem gefundenen Dart genug Änderung,
sucht `fit_darts` darin nach weiteren.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from itertools import combinations, product

import cv2
import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.vision.calibration import Calibration, ImageLine
from finn_gewinnt.vision.camera import Camera, camera_from
from finn_gewinnt.vision.dart_axis import (
    CLOSE_PX,
    DIFF_THRESHOLD,
    MAX_CHANGED_SHARE,
    change_mask,
    disc_mask,
    relit,
)
from finn_gewinnt.vision.placement import Placement


@dataclass(frozen=True)
class DartShape:
    """Maße in mm."""

    tip_length: float  # sichtbar vom Einstich bis zum Barrel
    tip_diameter: float
    barrel_length: float
    barrel_diameter: float
    shaft_length: float  # vom Barrel bis zum Beginn der Flights
    shaft_diameter: float
    flight_length: float
    flight_width: float  # von Spitze zu Spitze zweier gegenüberliegender Flügel

    @property
    def length(self) -> float:
        return self.tip_length + self.barrel_length + self.shaft_length + self.flight_length


# Übliche Mittelwerte, Quellen in tools/synth/variants.py: Barrel 43 bis 55 lang und 6,2 bis 8,0
# dick, Schaft kurz 35 bis mittel 48, Standard-Flights 42 x 34. Spitze wie am Referenzdart.
GENERIC_SHAPE = DartShape(
    tip_length=12.0,
    tip_diameter=2.3,
    barrel_length=50.0,
    barrel_diameter=7.0,
    shaft_length=41.0,
    shaft_diameter=3.5,
    flight_length=42.0,
    flight_width=34.0,
)

# Gewicht eines Pixels im Deckungsmaß. Form und Größe fremder Flights sind unbekannt.
BODY_WEIGHT = 4
FLIGHT_WEIGHT = 1
# Veränderte Pixel, die kein Dartteil erklärt
MISSED_WEIGHT = 1.0
# Umriss eines Flügels: (Anteil der Flightlänge ab dem Schaft, Anteil der halben Breite)
WING = ((0.0, 0.0), (0.45, 1.0), (1.0, 1.0), (1.0, 0.0))
WINGS = 4

# Bildvorbereitung
STUCK_DILATE_PX = 5
# Nur Flecken, die bis so nah an die Scheibe reichen und so groß sind
BOARD_MARGIN_PX = 30
MIN_BLOB_PX = 40
# Verkleinerung für die grobe und die feine Suche
COARSE_SCALE = 4
FINE_SCALE = 2
# Anteil, ab dem ein verkleinertes Pixel als gesetzt gilt
SMALL_SET = 110
# Weniger veränderte Pixel (volle Auflösung) sagen nichts über den Dart
MIN_CHANGED_PX = 250
MIN_CAMERAS = 2

# Raster über die ganze Scheibe: Abstand der Einstiche, Neigungen, Richtungen, Punkte je Achse
GRID_MM = 9.0
GRID_RADIUS_MM = 218.0
GRID_TILTS = (14.0, 28.0, 42.0)
GRID_LEANS = tuple(range(0, 360, 45))
GRID_SAMPLES = 12
GRID_BEST = 40

SPINS = (0.0, 30.0, 60.0)
# Höhe des hinteren Stützpunkts über dem Einstich, etwa bei den Flights
PIVOT_MM = 120.0
MAX_TILT = 75.0
# Startlagen gelten als verschieden ab diesem Abstand oder Winkel
APART_MM = 12.0
APART_DEGREES = 20.0
STARTS = 6
FINE_STARTS = 2
# Schrittweiten (Einstich in mm, Drehung in Grad) je Durchgang
COARSE_STEPS = ((6.0, 22.0), (3.0, 11.0))
FINE_STEPS = ((2.0, 8.0), (1.0, 4.0), (0.5, 2.0))
# Der hintere Stützpunkt bewegt sich in so viel größeren Schritten
TAIL_STEP_FACTOR = 3.0
MAX_SWEEPS = 4

# Darunter deckt der Dart die Änderung zu schlecht, Herkunft in docs/genauigkeit.md
MIN_SCORE = 0.35
# Für jeden weiteren Dart strenger, sonst wird aus Resten des ersten einer
MIN_FURTHER_SCORE = 0.43
# Kantenlänge, mit der der Umriss eines gefundenen Darts vor dem Ausblenden wächst
HIDE_DILATE_PX = 25


@dataclass(frozen=True)
class _View:
    camera: Camera
    changed: np.ndarray  # 0 oder 1
    visible: np.ndarray  # 0, wo das Bild nichts über den Dart sagt
    changed_count: int


@dataclass(frozen=True)
class Fit:
    placement: Placement
    score: float  # gewichtete Deckung, 0 bis 1


def _view(camera: Camera, changed: np.ndarray, visible: np.ndarray) -> _View:
    changed = changed & visible
    return _View(camera, changed, visible, cv2.countNonZero(changed))


def _change_mask(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    """Wie `change_mask`, rechnet aber nur im Rechteck um die Unterschiede, das ist schneller."""
    same = cv2.inRange(cv2.absdiff(before, after), (0, 0, 0), (DIFF_THRESHOLD,) * 3)
    x, y, width, height = cv2.boundingRect(cv2.bitwise_not(same))
    mask = np.zeros(same.shape, np.uint8)
    if width:
        # Mit Rand, damit das Schließen der Lücken wie auf dem ganzen Bild wirkt
        area = np.s_[
            max(y - CLOSE_PX, 0) : y + height + CLOSE_PX,
            max(x - CLOSE_PX, 0) : x + width + CLOSE_PX,
        ]
        mask[area] = change_mask(before[area], after[area])
    return mask


def _views(
    before: Mapping[str, np.ndarray],
    after: Mapping[str, np.ndarray],
    empty: Mapping[str, np.ndarray],
    calibrations: Mapping[str, Calibration],
) -> list[_View]:
    """Änderung je Kamera. Wo Darts stecken, ist der neue davor nicht vom Vorher-Bild zu trennen."""
    views = []
    wide = np.ones((2 * BOARD_MARGIN_PX + 1,) * 2, np.uint8)
    for name, calibration in calibrations.items():
        disc = disc_mask(calibration, board.BOARD_RADIUS)
        changed = _change_mask(before[name], after[name])
        if changed[disc].mean() > MAX_CHANGED_SHARE:
            continue
        stuck = _change_mask(relit(empty[name], before[name], disc), before[name])
        stuck = cv2.dilate(stuck, np.ones((STUCK_DILATE_PX,) * 2, np.uint8))
        changed &= 1 - stuck
        count, labels, stats, _ = cv2.connectedComponentsWithStats(changed)
        near = cv2.dilate(disc.astype(np.uint8), wide)
        keep = np.zeros(count, np.uint8)
        keep[labels[(near > 0) & (changed > 0)]] = 1
        keep &= stats[:, cv2.CC_STAT_AREA] >= MIN_BLOB_PX
        changed = keep[labels]
        view = _view(camera_from(calibration), changed, 1 - stuck)
        if view.changed_count >= MIN_CHANGED_PX:
            views.append(view)
    return views


def _scaled(view: _View, factor: int) -> _View:
    camera = view.camera
    size = camera.size[0] // factor, camera.size[1] // factor
    camera = replace(
        camera,
        focal=camera.focal / factor,
        center=(camera.center + 0.5) / factor - 0.5,
        size=size,
    )

    def small(mask: np.ndarray) -> np.ndarray:
        shrunk = cv2.resize(mask * 255, size, interpolation=cv2.INTER_AREA)
        return (shrunk > SMALL_SET).astype(np.uint8)

    return _view(camera, small(view.changed), small(view.visible))


@cache
def _model(shape: DartShape) -> tuple[np.ndarray, np.ndarray]:
    """Punkte im Körper: 4 auf der Achse von der Spitze bis zu den Flights, dann je Flügel die
    Ecken. Dazu die Radien der 3 Achsenstücke.
    """
    barrel = shape.tip_length
    shaft = barrel + shape.barrel_length
    flight = shaft + shape.shaft_length
    axis = [(0, 0, z) for z in (0.0, barrel, shaft, flight)]
    wings = []
    for wing in range(WINGS):
        angle = 2 * math.pi * wing / WINGS
        for along, out in WING:
            radius = out * shape.flight_width / 2
            z = flight + along * shape.flight_length
            wings.append((radius * math.cos(angle), radius * math.sin(angle), z))
    radii = np.array((shape.tip_diameter, shape.barrel_diameter, shape.shaft_diameter)) / 2
    return np.array(axis + wings, float), radii


def _draw(view: _View, points: np.ndarray, radii: np.ndarray):
    """Gewichteter Umriss im Rechteck um den Dart: Maske, Ecke oben links, Ecke unten rechts."""
    camera = view.camera
    seen = points @ camera.rotation.T + camera.translation
    depth = seen[:, 2:]
    pixels = (camera.focal * seen[:, :2] / depth + camera.center).astype(np.float32)
    # Je Achsenstück ein Trapez in der Breite seines Durchmessers
    start, end = pixels[:3], pixels[1:4]
    along = end - start
    across = along[:, ::-1] * (-1, 1)
    half = np.maximum(camera.focal * radii / depth[1:4, 0], 0.5)
    side = across * (half / np.maximum(np.hypot(along[:, 0], along[:, 1]), 1e-6))[:, None]
    body = np.stack((start + side, end + side, end - side, start - side), axis=1)
    outlines = np.concatenate((pixels[4:], body.reshape(-1, 2))).astype(np.float32)
    left, top, width, height = cv2.boundingRect(outlines)
    x0, y0 = max(left - 1, 0), max(top - 1, 0)
    x1 = min(left + width + 1, camera.size[0])
    y1 = min(top + height + 1, camera.size[1])
    if x1 <= x0 or y1 <= y0:
        return None
    mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
    # 4 Nachkommabits
    fixed = ((outlines - (x0, y0)) * 16 + 0.5).astype(np.int32)
    wing = len(WING)
    for first in range(0, WINGS * wing, wing):
        cv2.fillConvexPoly(mask, fixed[first : first + wing], FLIGHT_WEIGHT, cv2.LINE_8, 4)
    for first in range(WINGS * wing, len(fixed), 4):
        cv2.fillConvexPoly(mask, fixed[first : first + 4], BODY_WEIGHT, cv2.LINE_8, 4)
    return mask, (x0, y0), (x1, y1)


def _score(views: Sequence[_View], shape: DartShape, placement: Placement) -> float:
    """Gewichtete Deckung von Umriss und Änderung über alle Kameras, 0 bis 1."""
    model, radii = _model(shape)
    points = placement.to_board(model)
    common = either = 0.0
    for view in views:
        covered = 0
        drawn = _draw(view, points, radii)
        if drawn:
            mask, (x0, y0), (x1, y1) = drawn
            mask *= view.visible[y0:y1, x0:x1]
            hit = mask * view.changed[y0:y1, x0:x1]
            common += cv2.sumElems(hit)[0]
            either += cv2.sumElems(mask)[0]
            covered = cv2.countNonZero(hit)
        either += MISSED_WEIGHT * (view.changed_count - covered)
    return common / max(either, 1.0)


# Eine Lage als Zahlen: Einstich x, y, hinterer Stützpunkt x, y und Drehung
def _placement(pose: np.ndarray) -> Placement:
    x, y, tail_x, tail_y, spin = map(float, pose)
    dx, dy = tail_x - x, tail_y - y
    tilt = min(math.degrees(math.atan2(math.hypot(dx, dy), PIVOT_MM)), MAX_TILT)
    lean = math.degrees(math.atan2(dx, dy)) % 360
    return Placement(BoardPoint(x, y), tilt, lean, spin % (360 / WINGS))


def _pose(point: np.ndarray, direction: np.ndarray) -> np.ndarray:
    tail = point + direction[:2] / direction[2] * PIVOT_MM
    return np.array((*point, *tail, 0.0))


def _direction(tilt: float, lean: float) -> np.ndarray:
    t, a = math.radians(tilt), math.radians(lean)
    return np.array((math.sin(t) * math.sin(a), math.sin(t) * math.cos(a), math.cos(t)))


def _axis_starts(
    axes: Mapping[str, ImageLine], calibrations: Mapping[str, Calibration]
) -> list[np.ndarray]:
    """Je Paar von Achsen: Der Dart liegt in beiden Ebenen durch Kamera und Bildlinie."""
    planes = []
    for name, line in axes.items():
        tail, tip = (np.array((p.x, p.y)) for p in calibrations[name].to_board(line))
        position = camera_from(calibrations[name]).position
        normal = np.cross(np.r_[tip - tail, 0.0], position - np.r_[tip, 0.0])
        normal /= np.linalg.norm(normal)
        planes.append((normal, normal @ np.r_[tip, 0.0]))
    starts = []
    for (first, a), (second, b) in combinations(planes, 2):
        direction = np.cross(first, second)
        matrix = np.array((first[:2], second[:2]))
        if abs(np.linalg.det(matrix)) < 1e-3 or abs(direction[2]) < 1e-3:
            continue
        point = np.linalg.solve(matrix, (a, b))
        direction *= np.sign(direction[2])
        tilt = math.degrees(math.acos(direction[2] / np.linalg.norm(direction)))
        if np.linalg.norm(point) <= GRID_RADIUS_MM and tilt <= MAX_TILT:
            starts.append(_pose(point, direction))
    return starts


@cache
def _grid(shape: DartShape) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Einstiche, Richtungen und alle Achsenpunkte dazu (Einstiche x Richtungen x Punkte, 3)."""
    steps = np.arange(-GRID_RADIUS_MM, GRID_RADIUS_MM + 1, GRID_MM)
    points = np.array(list(product(steps, steps)))
    points = points[np.linalg.norm(points, axis=1) <= GRID_RADIUS_MM]
    poses = [(0.0, 0.0), *product(GRID_TILTS, GRID_LEANS)]
    directions = np.array([_direction(*p) for p in poses])
    along = np.linspace(shape.tip_length * 0.7, shape.length - 5, GRID_SAMPLES)
    axis = directions[:, None, :] * along[:, None]
    samples = np.broadcast_to(axis, (len(points), *axis.shape)).copy()
    samples[..., :2] += points[:, None, None, :]
    return points, directions, samples.reshape(-1, 3).astype(np.float32)


def _grid_starts(views: Sequence[_View], shape: DartShape) -> list[np.ndarray]:
    """Alle Lagen des Rasters auf einmal: wie viel der Achse auf veränderten Pixeln liegt."""
    points, directions, samples = _grid(shape)
    shaped = (len(points), len(directions), GRID_SAMPLES)
    hits = np.zeros(shaped[:2], np.float32)
    seen_count = np.zeros(shaped[:2], np.float32)
    for view in views:
        camera = view.camera
        intrinsic = np.array(
            ((camera.focal, 0, camera.center[0]), (0, camera.focal, camera.center[1]), (0, 0, 1))
        )
        matrix = intrinsic @ np.column_stack((camera.rotation, camera.translation))
        # Je Einstich eine Zeile: `remap` nimmt höchstens 32767 Zeilen und Spalten
        rows = samples.reshape(len(points), -1, 3)
        pixels = cv2.perspectiveTransform(rows, matrix)
        for total, mask in ((hits, view.changed), (seen_count, view.visible)):
            # Nächster Pixel, neben dem Bild 0
            found = cv2.remap(mask, pixels, None, cv2.INTER_NEAREST)
            total += found.reshape(shaped).sum(axis=2)
    values = (hits / np.maximum(seen_count, len(views) * GRID_SAMPLES / 3)).ravel()
    best = np.argpartition(-values, GRID_BEST)[:GRID_BEST]
    return [_pose(points[i], directions[j]) for i, j in (divmod(k, len(directions)) for k in best)]


def _apart(first: Placement, second: Placement) -> bool:
    distance = math.dist((first.point.x, first.point.y), (second.point.x, second.point.y))
    cosine = first.rotation()[:, 2] @ second.rotation()[:, 2]
    return distance > APART_MM or cosine < math.cos(math.radians(APART_DEGREES))


def _refine(
    views: Sequence[_View],
    shape: DartShape,
    value: float,
    pose: np.ndarray,
    steps: Sequence[tuple[float, float]],
) -> tuple[float, np.ndarray]:
    """Verschiebt einzeln Einstich, hinteren Stützpunkt, beide zusammen und die Drehung."""
    for shift, turn in steps:
        tail = shift * TAIL_STEP_FACTOR
        moves = [np.array((0, 0, 0, 0, s * turn)) for s in (-1, 1)]
        for unit, sign in product(((1, 0), (0, 1)), (-1, 1)):
            x, y = (sign * v for v in unit)
            moves += [
                np.array((x, y, x, y, 0)) * shift,
                np.array((x, y, 0, 0, 0)) * shift,
                np.array((0, 0, x, y, 0)) * tail,
            ]
        for _ in range(MAX_SWEEPS):
            improved = False
            for move in moves:
                candidate = pose + move
                other = _score(views, shape, _placement(candidate))
                if other > value:
                    value, pose, improved = other, candidate, True
            if not improved:
                break
    return value, pose


def _ranked(
    views: Sequence[_View], shape: DartShape, poses: Sequence[np.ndarray]
) -> list[tuple[float, np.ndarray]]:
    scored = [(_score(views, shape, _placement(p)), p) for p in poses]
    return sorted(scored, key=lambda s: s[0], reverse=True)


def search_dart(
    before: Mapping[str, np.ndarray],
    after: Mapping[str, np.ndarray],
    empty: Mapping[str, np.ndarray],
    calibrations: Mapping[str, Calibration],
    axes: Mapping[str, ImageLine],
    shape: DartShape = GENERIC_SHAPE,
) -> Fit | None:
    """Beste Lage ohne Rücksicht darauf, wie gut sie deckt. None: zu wenig zu sehen."""
    full = _views(before, after, empty, calibrations)
    if len(full) < MIN_CAMERAS:
        return None
    return _search(full, calibrations, axes, shape)


def _search(
    full: Sequence[_View],
    calibrations: Mapping[str, Calibration],
    axes: Mapping[str, ImageLine],
    shape: DartShape,
) -> Fit:
    coarse = [_scaled(v, COARSE_SCALE) for v in full]
    poses = _axis_starts(axes, calibrations) + _grid_starts(coarse, shape)
    spun = [p + (0, 0, 0, 0, spin) for p in poses for spin in SPINS]
    starts: list[tuple[float, np.ndarray]] = []
    for value, pose in _ranked(coarse, shape, spun):
        if all(_apart(_placement(pose), _placement(p)) for _, p in starts):
            starts.append((value, pose))
        if len(starts) == STARTS:
            break
    refined = [_refine(coarse, shape, v, p, COARSE_STEPS) for v, p in starts]
    refined.sort(key=lambda r: r[0], reverse=True)
    fine = [_scaled(v, FINE_SCALE) for v in full]
    best = _ranked(fine, shape, [p for _, p in refined[:FINE_STARTS]])
    value, pose = max((_refine(fine, shape, v, p, FINE_STEPS) for v, p in best), key=lambda r: r[0])
    return Fit(_placement(pose), value)


def fit_dart(
    before: Mapping[str, np.ndarray],
    after: Mapping[str, np.ndarray],
    empty: Mapping[str, np.ndarray],
    calibrations: Mapping[str, Calibration],
    axes: Mapping[str, ImageLine],
    shape: DartShape = GENERIC_SHAPE,
) -> BoardPoint | None:
    """Einstich, None: Enthaltung.

    `calibrations` enthält nur die auswertbaren Kameras, `axes` die Achsen der Regeln.
    """
    found = search_dart(before, after, empty, calibrations, axes, shape)
    if found is None or found.score < MIN_SCORE:
        return None
    return found.placement.point


def _without(view: _View, placement: Placement, shape: DartShape) -> _View:
    """Blendet den Dart samt Rand aus, kleine Reste an seinem Umriss zählen nicht."""
    model, radii = _model(shape)
    hidden = np.zeros_like(view.changed)
    drawn = _draw(view, placement.to_board(model), radii)
    if drawn:
        mask, (x0, y0), (x1, y1) = drawn
        hidden[y0:y1, x0:x1] = mask > 0
    hidden = cv2.dilate(hidden, np.ones((HIDE_DILATE_PX,) * 2, np.uint8))
    visible = view.visible & (1 - hidden)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(view.changed & visible)
    keep = (stats[:, cv2.CC_STAT_AREA] >= MIN_BLOB_PX).astype(np.uint8)
    keep[0] = 0  # Hintergrund
    return _view(view.camera, keep[labels], visible)


def _remaining(views: Sequence[_View], placement: Placement, shape: DartShape) -> list[_View]:
    rest = (_without(view, placement, shape) for view in views)
    return [view for view in rest if view.changed_count >= MIN_CHANGED_PX]


def fit_darts(
    before: Mapping[str, np.ndarray],
    after: Mapping[str, np.ndarray],
    empty: Mapping[str, np.ndarray],
    calibrations: Mapping[str, Calibration],
    axes: Mapping[str, ImageLine],
    limit: int,
    shape: DartShape = GENERIC_SHAPE,
) -> list[BoardPoint]:
    """Einstiche von höchstens `limit` Darts derselben Änderung, die beste Deckung zuerst.

    Die Wurfreihenfolge bleibt unbekannt. Leer: Enthaltung, schon der erste Dart deckt zu wenig.
    """
    views = _views(before, after, empty, calibrations)
    found: list[Fit] = []
    while len(found) < limit and len(views) >= MIN_CAMERAS:
        # Die Achsen der Regeln gehören zum ersten Dart
        fit = _search(views, calibrations, {} if found else axes, shape)
        if fit.score < (MIN_FURTHER_SCORE if found else MIN_SCORE):
            break
        found.append(fit)
        if len(found) < limit:
            views = _remaining(views, fit.placement, shape)
    found.sort(key=lambda fit: fit.score, reverse=True)
    return [fit.placement.point for fit in found]
