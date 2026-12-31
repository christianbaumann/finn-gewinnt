"""Sichtbare Stahlspitze in der Verlängerung einer Dartachse.

Die Achse endet oft am Barrel. Davor liegt die Spitze: wenige Pixel breit und im Bild nachher
anders als vorher. Verfolgt wird diese schmale Spur, bis sie endet.
"""

import cv2
import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration, ImageLine, ImagePoint

# Abgesucht wird vom Ende der Achse so weit zurück und voraus, in Pixel
BACK_PX = 20
REACH_PX = 35
# Halbe Breite des abgesuchten Streifens: so weit darf die Spur neben der Achse liegen
HALF_WIDTH_PX = 9
# Grauwerte, stärkster Unterschied der 3 Farbkanäle
MIN_DIFF = 25
# Die Breite zählt bis zu diesem Anteil des stärksten Unterschieds quer zur Spur
EDGE_SHARE = 0.5
# Von einer Zeile zur nächsten rückt die Spur höchstens so weit zur Seite
MAX_STEP_PX = 2
# Weiter darf die Spur eines Stücks Stahl nicht abknicken, sonst folgt sie etwa dem Schatten
MAX_BEND_PX = 4
# Stahl ist schmaler, Barrel und Schaft sind breiter
MAX_STEEL_WIDTH_PX = 8
# Kürzer ist kein Stück Stahl, sondern etwa eine Ecke des Barrels
MIN_STEEL_PX = 8
# Über dem Draht verschwindet die Spitze kurz
MAX_GAP_PX = 6


def _strip(image: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    x, y = pixels[..., 0].astype(np.float32), pixels[..., 1].astype(np.float32)
    return cv2.remap(image, x, y, cv2.INTER_LINEAR)


def _run(profile: np.ndarray, center: int) -> tuple[int, int] | None:
    """Erster und letzter Index des Unterschieds quer zur Spur nahe `center`."""
    low = max(center - MAX_STEP_PX, 0)
    near = profile[low : center + MAX_STEP_PX + 1]
    peak = low + int(near.argmax())
    if profile[peak] < MIN_DIFF:
        return None
    outside = np.flatnonzero(profile < max(MIN_DIFF, EDGE_SHARE * profile[peak]))
    first = outside[outside < peak].max(initial=-1) + 1
    last = outside[outside > peak].min(initial=len(profile)) - 1
    return int(first), int(last)


def _trace(difference: np.ndarray) -> tuple[int, int] | None:
    """Zeile und Spalte, in der die schmale Spur endet, None ohne klares Ende.

    Zeilen laufen entlang der Achse zur Spitze, Spalten quer dazu.
    """
    center = difference.shape[1] // 2
    steel, gap, start, end = 0, 0, 0, None
    for row, profile in enumerate(difference):
        run = _run(profile, center)
        if run is None:
            gap += 1
            if gap > MAX_GAP_PX:
                break
            continue
        gap = 0
        first, last = run
        # Am Rand des Streifens ist die Breite unbekannt
        if last - first + 1 > MAX_STEEL_WIDTH_PX or first == 0 or last == len(profile) - 1:
            steel, end = 0, None
            continue
        center = (first + last) // 2
        if not steel:
            start = center
        elif abs(center - start) > MAX_BEND_PX:
            return None
        steel, end = steel + 1, (row, center)
    # Läuft die Spur über den Streifen hinaus, ist es eher ein Draht oder Schatten
    if steel < MIN_STEEL_PX or end[0] >= len(difference) - 1 - MAX_GAP_PX:
        return None
    return end


def find_steel_tip(
    before: np.ndarray, after: np.ndarray, calibration: Calibration, axis: ImageLine
) -> ImagePoint | None:
    """Bildpunkt, an dem die sichtbare Spitze in der Scheibe verschwindet.

    Die Achse ist die aus `find_dart_axis`, ihr zweiter Punkt das sichtbare Spitzenende.
    None, wenn kein schmales Stück mit klarem Ende zu sehen ist.
    """
    tail, end = np.array(axis)
    along = (end - tail) / np.linalg.norm(end - tail)
    across = np.array((-along[1], along[0]))
    rows = np.arange(-BACK_PX, REACH_PX + 1)[:, None, None]
    columns = np.arange(-HALF_WIDTH_PX, HALF_WIDTH_PX + 1)[None, :, None]
    pixels = end + rows * along + columns * across
    difference = cv2.absdiff(_strip(before, pixels), _strip(after, pixels)).max(axis=2)
    found = _trace(difference)
    if found is None:
        return None
    x, y = pixels[found]
    point = calibration.point_to_board((x, y))
    if np.hypot(point.x, point.y) > board.BOARD_RADIUS:
        return None
    return float(x), float(y)
