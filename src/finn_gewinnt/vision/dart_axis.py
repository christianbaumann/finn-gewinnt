"""Achse des neuen Darts aus den Bildern vor und nach dem Einstich."""

import cv2
import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration, ImageLine

# Grauwerte, stärkster Unterschied der 3 Farbkanäle
DIFF_THRESHOLD = 28
# Schatten: alle Kanäle um einen ähnlichen Faktor dunkler
SHADOW_MIN_FACTOR = 0.55
SHADOW_MAX_FACTOR_SPREAD = 0.12
# Schließt Lücken, wo Dart und Untergrund gleich aussehen
CLOSE_PX = 7
MIN_AREA_PX = 250
MIN_LENGTH_PX = 40
# Weitere Teile desselben Darts liegen so nah an der Achse
JOIN_DISTANCE_PX = 12
# Mehr veränderte Scheibenfläche ist kein Dart, sondern Licht oder etwas davor
MAX_CHANGED_SHARE = 0.25
SLICE_PX = 4
# Schaft und Barrel sind schmaler als die Flights
MAX_SHAFT_WIDTH_PX = 30
MIN_SHAFT_SLICES = 5
OUTLIER_PX = 3.0
# Abstand des ersten Linienpunkts vom Spitzenende
LINE_LENGTH_PX = 60


def _change_mask(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    changed = cv2.absdiff(before, after).max(axis=2) > DIFF_THRESHOLD
    factor = (after.astype(np.float32) + 1) / (before.astype(np.float32) + 1)
    low, high = factor.min(axis=2), factor.max(axis=2)
    shadow = (low >= SHADOW_MIN_FACTOR) & (high < 1) & (high - low <= SHADOW_MAX_FACTOR_SPREAD)
    mask = (changed & ~shadow).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((CLOSE_PX, CLOSE_PX), np.uint8))


def _board_mask(calibration: Calibration) -> np.ndarray:
    circle = [board.polar(board.BOARD_RADIUS, d) for d in range(0, 360, 5)]
    outline = calibration.project(np.array([(p.x, p.y) for p in circle]))
    width, height = calibration.size
    mask = np.zeros((height, width), np.uint8)
    cv2.fillConvexPoly(mask, outline.round().astype(np.int32), 1)
    return mask.astype(bool)


def _principal_axis(pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Schwerpunkt und Richtung der größten Ausdehnung."""
    center = pixels.mean(axis=0)
    _, _, directions = np.linalg.svd(pixels - center, full_matrices=False)
    return center, directions[0]


def _across(pixels: np.ndarray, center: np.ndarray, direction: np.ndarray) -> np.ndarray:
    return (pixels - center) @ np.array([-direction[1], direction[0]])


def _dart_pixels(mask: np.ndarray, on_board: np.ndarray) -> np.ndarray | None:
    """Größter Fleck auf der Scheibe samt den Teilen in seiner Verlängerung."""
    count, labels = cv2.connectedComponents(mask)
    parts = []
    for label in range(1, count):
        rows, cols = np.nonzero(labels == label)
        if len(rows) >= MIN_AREA_PX:
            parts.append((np.c_[cols, rows].astype(float), on_board[rows, cols].any()))
    touching = [pixels for pixels, touches in parts if touches]
    if not touching:
        return None
    main = max(touching, key=len)
    center, direction = _principal_axis(main)
    return np.vstack(
        [
            pixels
            for pixels, _ in parts
            if pixels is main
            or abs(np.median(_across(pixels, center, direction))) <= JOIN_DISTANCE_PX
        ]
    )


def _slices(pixels: np.ndarray, center: np.ndarray, direction: np.ndarray):
    """Je Scheibchen quer zur Achse: Position entlang der Achse, Mitte und Breite."""
    along = (pixels - center) @ direction
    bins = ((along - along.min()) // SLICE_PX).astype(int)
    across = _across(pixels, center, direction)
    positions, centers, widths = [], [], []
    for index in np.unique(bins):
        inside = bins == index
        positions.append(along[inside].mean())
        centers.append(pixels[inside].mean(axis=0))
        widths.append(np.ptp(across[inside]) + 1)
    return np.array(positions), np.array(centers), np.array(widths)


def find_dart_axis(
    before: np.ndarray, after: np.ndarray, calibration: Calibration
) -> ImageLine | None:
    """Linie entlang der Dartachse, der zweite Punkt ist das sichtbare Spitzenende."""
    changed, on_board = _change_mask(before, after), _board_mask(calibration)
    if changed[on_board].mean() > MAX_CHANGED_SHARE:
        return None
    pixels = _dart_pixels(changed, on_board)
    if pixels is None:
        return None
    center, direction = _principal_axis(pixels)
    positions, centers, widths = _slices(pixels, center, direction)
    if np.ptp(positions) < MIN_LENGTH_PX:
        return None
    # Das Ende mit den Flights ist breiter, die Richtung zeigt danach zur Spitze
    quarter = max(len(widths) // 4, 1)
    if widths[-quarter:].mean() > widths[:quarter].mean():
        direction, positions = -direction, -positions
        order = slice(None, None, -1)
        positions, centers, widths = positions[order], centers[order], widths[order]
    narrow = widths <= MAX_SHAFT_WIDTH_PX
    if narrow.sum() >= MIN_SHAFT_SLICES:
        used = centers[narrow]
        for _ in range(3):
            center, fitted = _principal_axis(used)
            kept = centers[narrow][np.abs(_across(centers[narrow], center, fitted)) <= OUTLIER_PX]
            if len(kept) < MIN_SHAFT_SLICES:
                break
            used = kept
        center, fitted = _principal_axis(used)
        direction = fitted if fitted @ direction > 0 else -fitted
    tip = center + ((pixels - center) @ direction).max() * direction
    tail = tip - LINE_LENGTH_PX * direction
    return (float(tail[0]), float(tail[1])), (float(tip[0]), float(tip[1]))
