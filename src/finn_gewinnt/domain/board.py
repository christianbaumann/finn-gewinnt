"""Genormte Maße der Steeldart-Scheibe und Punkte aus einer Position in mm.

Ursprung ist die Mitte des Bull, x zeigt nach rechts, y zur 20.
"""

import math
from dataclasses import dataclass

# Radien bis zur Drahtmitte in mm, an der echten Scheibe (Winmau Blade 6) gemessen.
# Die Normmaße 107 und 170 meinen die Drahtaußenkante, 8 mm Ringbreite das Maß zwischen den Drähten.
BULL_RADIUS = 6.9
OUTER_BULL_RADIUS = 16.3
TRIPLE_INNER_RADIUS = 96.5
TRIPLE_OUTER_RADIUS = 107.0
DOUBLE_INNER_RADIUS = 159.6
DOUBLE_OUTER_RADIUS = 170.7
# Ganze Scheibe samt Zahlenring
BOARD_RADIUS = 225.5

# Im Uhrzeigersinn ab oben
SECTORS = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)
SECTOR_DEGREES = 360 / len(SECTORS)

BULL_POINTS = 50
OUTER_BULL_POINTS = 25


@dataclass(frozen=True)
class BoardPoint:
    x: float
    y: float


@dataclass(frozen=True)
class Score:
    label: str  # z. B. "D15", "T20", "7", "25", "BULL", "0"
    points: int


def polar(radius: float, degrees: float) -> BoardPoint:
    """Punkt aus Abstand zur Mitte und Winkel im Uhrzeigersinn ab oben."""
    angle = math.radians(degrees)
    return BoardPoint(radius * math.sin(angle), radius * math.cos(angle))


def score_at(p: BoardPoint) -> Score:
    radius = math.hypot(p.x, p.y)
    if radius <= BULL_RADIUS:
        return Score("BULL", BULL_POINTS)
    if radius <= OUTER_BULL_RADIUS:
        return Score("25", OUTER_BULL_POINTS)
    if radius > DOUBLE_OUTER_RADIUS:
        return Score("0", 0)
    degrees = math.degrees(math.atan2(p.x, p.y))
    sector = SECTORS[int((degrees + SECTOR_DEGREES / 2) // SECTOR_DEGREES) % len(SECTORS)]
    if TRIPLE_INNER_RADIUS <= radius <= TRIPLE_OUTER_RADIUS:
        return Score(f"T{sector}", 3 * sector)
    if radius >= DOUBLE_INNER_RADIUS:
        return Score(f"D{sector}", 2 * sector)
    return Score(str(sector), sector)


def is_inner_single(p: BoardPoint) -> bool:
    """Single-Fläche zwischen "25" und Triple."""
    return OUTER_BULL_RADIUS < math.hypot(p.x, p.y) < TRIPLE_INNER_RADIUS


def is_outer_single(p: BoardPoint) -> bool:
    """Single-Fläche zwischen Triple und Double."""
    return TRIPLE_OUTER_RADIUS < math.hypot(p.x, p.y) < DOUBLE_INNER_RADIUS


def boundary_distance(p: BoardPoint) -> float:
    """Abstand in mm zur nächsten Feldgrenze."""
    radius = math.hypot(p.x, p.y)
    rings = (
        BULL_RADIUS,
        OUTER_BULL_RADIUS,
        TRIPLE_INNER_RADIUS,
        TRIPLE_OUTER_RADIUS,
        DOUBLE_INNER_RADIUS,
        DOUBLE_OUTER_RADIUS,
    )
    distance = min(abs(radius - ring) for ring in rings)
    if OUTER_BULL_RADIUS < radius <= DOUBLE_OUTER_RADIUS:
        degrees = math.degrees(math.atan2(p.x, p.y))
        off_wire = degrees % SECTOR_DEGREES - SECTOR_DEGREES / 2
        distance = min(distance, radius * math.sin(math.radians(abs(off_wire))))
    return distance
