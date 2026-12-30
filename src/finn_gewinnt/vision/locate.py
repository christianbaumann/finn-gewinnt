"""Einstichpunkt aus den Dartachsen mehrerer Kameras, mit Sicherheit."""

import math
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.turn import Confidence
from finn_gewinnt.vision.calibration import BoardLine

MIN_LINES = 2
# Flachere Schnitte verstärken Messfehler zu stark
MIN_ANGLE_DEGREES = 15.0
# Weiter entfernte Linien gelten als falsch
MAX_LINE_DISTANCE_MM = 6.0
# Fast parallele Linien zählen nur, wenn ihre Spitzenenden so nah beisammen liegen.
# Sieht eine Kamera die Spitze nicht, liegt ihr Ende weiter hinten.
MAX_TIP_GAP_MM = 30.0
# Näher an der Feldgrenze ist ein Treffer höchstens knapp
MIN_BOUNDARY_MM = 2.0
SURE_CAMERAS = 3


@dataclass(frozen=True)
class Hit:
    point: BoardPoint
    cameras: int
    confidence: Confidence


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


def locate(lines: list[BoardLine]) -> Hit | None:
    """None, wenn weniger als 2 Kameras brauchbar sind.

    Bei Widerspruch zählt das Paar, dessen Schnittpunkt den Spitzenenden am nächsten liegt.
    """
    candidates = [_line(line) for line in lines]
    for size in range(len(candidates), MIN_LINES - 1, -1):
        found = []
        for subset in combinations(candidates, size):
            point = _estimate(list(subset))
            if _on_board(point) and (
                size == MIN_LINES
                or max(line.distance(point) for line in subset) <= MAX_LINE_DISTANCE_MM
            ):
                tips = sum(float(np.linalg.norm(point - line.tip)) for line in subset)
                found.append((tips, point))
        if found:
            x, y = min(found, key=lambda f: f[0])[1]
            point = BoardPoint(float(x), float(y))
            sure = size >= SURE_CAMERAS and board.boundary_distance(point) >= MIN_BOUNDARY_MM
            return Hit(point, size, Confidence.SURE if sure else Confidence.CLOSE)
    return None
