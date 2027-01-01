"""Einstichpunkt aus den Dartachsen mehrerer Kameras, mit Sicherheit."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.vision.calibration import BoardLine
from finn_gewinnt.vision.dart_axis import TIP_RADIUS_MM

MIN_LINES = 2
# Flachere Schnitte verstärken Messfehler zu stark
MIN_ANGLE_DEGREES = 15.0
# Weiter entfernte Linien gelten als falsch
MAX_LINE_DISTANCE_MM = 6.0
# Bis zu diesem Abstand passen drei Linien zusammen
CONSISTENT_DISTANCE_MM = 3.0
# Passen sie nicht, zählt ein Paar, das seinen Spitzenenden so viel näher liegt
PAIR_TIP_ADVANTAGE = 2.0
# Fast parallele Linien zählen nur, wenn ihre Spitzenenden so nah beisammen liegen.
# Sieht eine Kamera die Spitze nicht, liegt ihr Ende weiter hinten.
MAX_TIP_GAP_MM = 30.0
# Näher an der Feldgrenze ist ein Treffer höchstens knapp, bei Widerspruch um diesen weiter
MIN_BOUNDARY_MM = 2.0
SURE_CAMERAS = 3
# Schaut eine Kamera näher an der Dartachse auf den Dart, ist ihre Linie ungenau
MAX_LENGTHWISE_DEGREES = 20.0
# Liegen die Spitzenenden des Paars im Mittel weiter von seinem Schnittpunkt, zählt es nicht
MAX_PAIR_TIP_DISTANCE_MM = 30.0
# So weit neben der Scheibe darf eine Linie enden, die mit nur einer zweiten in die Wertung zeigt
MAX_END_RADIUS_MM = board.BOARD_RADIUS + MAX_TIP_GAP_MM


@dataclass(frozen=True)
class Hit:
    point: BoardPoint
    cameras: int
    confidence: Confidence
    check: bool = False  # "bitte prüfen"


@dataclass(frozen=True)
class _Line:
    tip: np.ndarray
    normal: np.ndarray

    def distance(self, point: np.ndarray) -> float:
        return float(abs((point - self.tip) @ self.normal))


def _line(line: BoardLine) -> _Line:
    tail, tip = (np.array((p.x, p.y)) for p in line)
    direction = (tip - tail) / np.linalg.norm(tip - tail)
    return _Line(tip, np.array([-direction[1], direction[0]]))


def _intersect(lines: list[_Line]) -> np.ndarray | None:
    """Punkt mit den kleinsten Abständen, None bei fast parallelen Linien."""
    widest = max(
        abs(a.normal[0] * b.normal[1] - a.normal[1] * b.normal[0])
        for a, b in combinations(lines, 2)
    )
    if widest < math.sin(math.radians(MIN_ANGLE_DEGREES)):
        return None
    normals = np.array([line.normal for line in lines])
    offsets = np.array([line.normal @ line.tip for line in lines])
    return np.linalg.lstsq(normals, offsets, rcond=None)[0]


def _estimate(lines: list[_Line]) -> np.ndarray | None:
    """Schnittpunkt, bei fast parallelem Paar die Mitte übereinstimmender Spitzenenden."""
    point = _intersect(lines)
    if point is not None or len(lines) != MIN_LINES:
        return point
    first, second = lines
    if np.linalg.norm(first.tip - second.tip) > MAX_TIP_GAP_MM:
        return None
    return (first.tip + second.tip) / 2


def _on_board(point: np.ndarray | None) -> bool:
    return point is not None and np.linalg.norm(point) <= board.BOARD_RADIUS


def _ends_too_far_out(pair: Sequence[_Line], point: np.ndarray) -> bool:
    """Von einem Dart in der Wertung ist mehr zu sehen als ein Stück weit neben der Scheibe."""
    return bool(np.linalg.norm(point) <= TIP_RADIUS_MM) and any(
        np.linalg.norm(line.tip) > MAX_END_RADIUS_MM for line in pair
    )


@dataclass(frozen=True)
class _Candidate:
    point: np.ndarray
    cameras: int
    tip_distance: float  # Mittel über die Linien
    line_distance: float  # der am weitesten entfernten Linie


def _best(lines: list[_Line], size: int) -> _Candidate | None:
    """Beste Auswahl aus size Linien: ihr Schnittpunkt liegt den Spitzenenden am nächsten."""
    found = []
    for subset in combinations(lines, size):
        point = _estimate(list(subset))
        if not _on_board(point) or (size == MIN_LINES and _ends_too_far_out(subset, point)):
            continue
        widest = max(line.distance(point) for line in subset)
        if size == MIN_LINES or widest <= MAX_LINE_DISTANCE_MM:
            tips = float(np.mean([np.linalg.norm(point - line.tip) for line in subset]))
            found.append(_Candidate(point, size, tips, widest))
    return min(found, key=lambda c: c.tip_distance, default=None)


def _select(lines: list[_Line]) -> _Candidate | None:
    """Möglichst viele Linien, außer sie widersprechen sich und ein Paar passt klar besser."""
    for size in range(len(lines), MIN_LINES - 1, -1):
        best = _best(lines, size)
        if best is None:
            continue
        if size > MIN_LINES and best.line_distance > CONSISTENT_DISTANCE_MM:
            pair = _best(lines, MIN_LINES)
            if pair and pair.tip_distance * PAIR_TIP_ADVANTAGE < best.tip_distance:
                return pair
        return best
    return None


def _view_plane(line: _Line, camera: np.ndarray) -> np.ndarray:
    """Normale der Ebene durch die Kamera und ihre Linie auf der Scheibe."""
    along = np.array((-line.normal[1], line.normal[0], 0.0))
    normal = np.cross(along, camera - np.r_[line.tip, 0.0])
    return normal / np.linalg.norm(normal)


def _lengthwise_angle(
    pair: list[_Line], cameras: list[np.ndarray], other: np.ndarray, point: np.ndarray
) -> float | None:
    """Winkel in Grad, unter dem die Kamera other auf den Dart schaut, den das Paar in 3D sieht."""
    axis = np.cross(
        *(_view_plane(line, camera) for line, camera in zip(pair, cameras, strict=True))
    )
    ray = other - np.r_[point, 0.0]
    length = np.linalg.norm(axis) * np.linalg.norm(ray)
    if np.isclose(length, 0):
        return None
    return math.degrees(math.acos(min(1.0, float(abs(axis @ ray) / length))))


def _without_lengthwise(
    lines: list[_Line], cameras: Sequence[np.ndarray | None]
) -> _Candidate | None:
    """Das Paar, dem eine fast längs auf den Dart schauende dritte Kamera widerspricht."""
    if len(lines) != SURE_CAMERAS or any(camera is None for camera in cameras):
        return None
    for first, second, other in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
        pair = [lines[first], lines[second]]
        best = _best(pair, MIN_LINES)
        if (
            best is None
            or best.tip_distance > MAX_PAIR_TIP_DISTANCE_MM
            or lines[other].distance(best.point) <= CONSISTENT_DISTANCE_MM
        ):
            continue
        positions = [cameras[first], cameras[second]]
        angle = _lengthwise_angle(pair, positions, cameras[other], best.point)
        if angle is not None and angle < MAX_LENGTHWISE_DEGREES:
            return best
    return None


def _point(candidate: _Candidate) -> BoardPoint:
    x, y = candidate.point
    return BoardPoint(float(x), float(y))


def locate(
    lines: list[BoardLine], cameras: Sequence[np.ndarray | None] | None = None
) -> Hit | None:
    """None, wenn weniger als 2 Kameras brauchbar sind.

    cameras: je Linie der Ort der Kamera in Scheiben-mm, soweit bekannt.
    """
    found = [_line(line) for line in lines]
    best = _select(found)
    if best is None:
        return None
    point = _point(best)
    pair = _without_lengthwise(found, cameras) if cameras else None
    # Nur ein anderes Feld ändert etwas, sonst bleiben Punkt und Status
    if pair and board.score_at(_point(pair)) != board.score_at(point):
        return Hit(_point(pair), pair.cameras, Confidence.CLOSE)
    sure = (
        best.cameras >= SURE_CAMERAS
        and board.boundary_distance(point) >= MIN_BOUNDARY_MM + best.line_distance
    )
    return Hit(point, best.cameras, Confidence.SURE if sure else Confidence.CLOSE)
