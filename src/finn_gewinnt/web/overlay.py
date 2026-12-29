"""Berechnete Feldgrenzen in Bildkoordinaten."""

import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration

RINGS = (
    board.BULL_RADIUS,
    board.OUTER_BULL_RADIUS,
    board.TRIPLE_INNER_RADIUS,
    board.TRIPLE_OUTER_RADIUS,
    board.DOUBLE_INNER_RADIUS,
    board.DOUBLE_OUTER_RADIUS,
)
# Zahlen zwischen Double-Ring und Zahlenring
LABEL_RADIUS = 185.0


def _project(calibration: Calibration, points: list[board.BoardPoint]) -> list[list[float]]:
    pixels = calibration.project(np.array([(p.x, p.y) for p in points]))
    return pixels.round(1).tolist()


def outlines(calibration: Calibration) -> dict:
    lines = [
        _project(calibration, [board.polar(radius, d) for d in range(0, 361, 3)])
        for radius in RINGS
    ]
    for n in range(len(board.SECTORS)):
        degrees = (n + 0.5) * board.SECTOR_DEGREES
        ends = (board.OUTER_BULL_RADIUS, board.DOUBLE_OUTER_RADIUS)
        lines.append(_project(calibration, [board.polar(r, degrees) for r in ends]))
    # Die Zahlen machen um 180 Grad vertauschte Klicks sichtbar
    positions = _project(
        calibration,
        [board.polar(LABEL_RADIUS, n * board.SECTOR_DEGREES) for n in range(len(board.SECTORS))],
    )
    labels = [
        {"text": str(sector), "position": position}
        for sector, position in zip(board.SECTORS, positions, strict=True)
    ]
    return {"lines": lines, "labels": labels}
