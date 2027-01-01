"""Achse des neuen Darts aus den Bildern vor und nach dem Einstich."""

from itertools import combinations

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
MIN_PART_PX = 120
MIN_DART_PX = 250
MIN_LENGTH_PX = 40
# Barrel oder Schaft: deutlich länger als breit, gibt die Richtung des Darts vor
MIN_ELONGATION = 3.0
# Weicht eine Linie mehr als etwa 70 Grad von der möglichen Dartrichtung ab, ist sie kein Dart
MIN_DIRECTION_MATCH = 0.35  # Kosinus
# Weitere Teile desselben Darts liegen so nah an der Achse (Flights bis zur halben Breite)
JOIN_DISTANCE_PX = 12
# Stücke eines zerfallenen Schafts: kleine Lücke, beide in Richtung des Ganzen
MAX_FRAGMENT_GAP_PX = 25
MIN_ALIGNMENT = 0.94  # Kosinus, etwa 20 Grad
# So viele Stücke in Dartrichtung wiegen mehr als die Linie eines schrägen Flecks
MIN_BARREL_PIECES = 2
# Größte Lücke, wo der schwarze Schaft vor schwarzem Feld verschwindet
MAX_GAP_PX = 150
# Zuerst zählt, was bis hierher reicht: am Scheibenrand ragt bewegter Hintergrund hinein
TIP_RADIUS_MM = 186
# So weit neben der Scheibe darf ein Dart im Bild enden, dessen Spitze nicht zu sehen ist
EDGE_MARGIN_PX = 10
# Liegt in der Scheibe kein Fleck, sind nur Teile des Darts weiter außen zu sehen
CLEAR_BOARD_MARGIN_PX = 30
# Wird dieser Anteil der Pixel steckender Darts frei, hat der neue Dart einen bewegt
MIN_MOVED_SHARE = 0.1
# Dann entfällt auch so weit neben den steckenden, was sich verändert hat
MOVED_MARGIN_PX = 4
# Mehr veränderte Scheibenfläche ist kein Dart, sondern Licht oder etwas davor
MAX_CHANGED_SHARE = 0.25
SLICE_PX = 4
# Schaft und Barrel sind schmaler als die Flights
MAX_SHAFT_WIDTH_PX = 30
MIN_SHAFT_SLICES = 5
OUTLIER_PX = 3.0
# Stützt sich die Anpassung auf weniger Scheibchen, zählt die Linie durch die meisten
MIN_SUPPORT_SLICES = 14
CONSENSUS_PX = 2.5
# Flecken ohne länglichen Kern: Stücke des Schafts so weit neben der erwarteten Richtung suchen
MAX_SHAFT_SEARCH_DEGREES = 40
SEARCH_STEP_DEGREES = 2
# Flights sitzen am Ende: liegen die breiten Stellen weiter vorn, wird ohne sie angepasst
MIN_WIDE_POSITION = 0.6  # Anteil der Länge ab der Spitze
# Bis zu diesem Anteil der Länge ab der Spitze liegen Barrel und Schaft. Schmale Stellen dahinter,
# meist Teile der Flights, entfallen, wenn sie im Mittel weiter neben der Linie davor liegen
SHAFT_POSITION = 0.63
MAX_REAR_OFFSET_PX = 10
# Auf weniger Scheibchen ist die Linie davor für diesen Vergleich zu unsicher
MIN_FRONT_SLICES = 11
# Flächen ab diesem Durchmesser entfallen dabei
WIDE_AREA_PX = 41
# Abstand des ersten Linienpunkts vom Spitzenende
LINE_LENGTH_PX = 60
# Jeder wievielte Pixel für die Helligkeit zählt
GAIN_STEP = 8


def change_mask(
    before: np.ndarray, after: np.ndarray, threshold: int = DIFF_THRESHOLD
) -> np.ndarray:
    """1, wo sich das Bild verändert hat, ohne Schatten und Rauschen."""
    # OpenCV statt .max(axis=2) und NumPy je Achse: die Live-Anzeige vergleicht laufend
    blue, green, red = cv2.split(cv2.absdiff(before, after))
    changed = cv2.max(cv2.max(blue, green), red) > threshold
    # Nur die veränderten Pixel auf Schatten prüfen
    factor = (after[changed].astype(np.float32) + 1) / (before[changed].astype(np.float32) + 1)
    first, second, third = factor.T
    low = np.minimum(np.minimum(first, second), third)
    high = np.maximum(np.maximum(first, second), third)
    shadow = (low >= SHADOW_MIN_FACTOR) & (high < 1) & (high - low <= SHADOW_MAX_FACTOR_SPREAD)
    changed[changed] = ~shadow
    mask = cv2.morphologyEx(changed.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((CLOSE_PX, CLOSE_PX), np.uint8))


def relit(empty: np.ndarray, image: np.ndarray, disc: np.ndarray) -> np.ndarray:
    """Leere Scheibe in der Helligkeit des Bilds, gemessen innerhalb von `disc`."""
    sample = np.s_[::GAIN_STEP, ::GAIN_STEP]
    now, then = (i[sample][disc[sample]].astype(np.float32) + 1 for i in (image, empty))
    return cv2.convertScaleAbs(empty, alpha=float(np.median(now / then)))


def _without_stuck_darts(
    changed: np.ndarray,
    empty: np.ndarray,
    before: np.ndarray,
    after: np.ndarray,
    disc: np.ndarray,
    threshold: int = DIFF_THRESHOLD,
) -> np.ndarray:
    """Stößt der neue Dart einen steckenden an, verändert sich auch dieser."""
    stuck = change_mask(relit(empty, before, disc), before, threshold)
    freed = stuck & (1 - change_mask(relit(empty, after, disc), after, threshold))
    if freed.sum() >= MIN_MOVED_SHARE * stuck.sum():
        side = 2 * MOVED_MARGIN_PX + 1
        stuck = cv2.dilate(stuck, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (side, side)))
    return cv2.morphologyEx(changed & (1 - stuck), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def disc_mask(calibration: Calibration, radius: float) -> np.ndarray:
    circle = [board.polar(radius, d) for d in range(0, 360, 5)]
    outline = calibration.project(np.array([(p.x, p.y) for p in circle]))
    width, height = calibration.size
    mask = np.zeros((height, width), np.uint8)
    cv2.fillConvexPoly(mask, outline.round().astype(np.int32), 1)
    return mask.astype(bool)


def _widened(mask: np.ndarray, margin: int) -> np.ndarray:
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1, 2 * margin + 1))
    return cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)


def _principal_axis(pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Schwerpunkt und Richtung der größten Ausdehnung."""
    center = pixels.mean(axis=0)
    _, _, directions = np.linalg.svd(pixels - center, full_matrices=False)
    return center, directions[0]


def _across(pixels: np.ndarray, center: np.ndarray, direction: np.ndarray) -> np.ndarray:
    return (pixels - center) @ np.array([-direction[1], direction[0]])


def _extent(pixels: np.ndarray, center: np.ndarray, direction: np.ndarray):
    along = (pixels - center) @ direction
    return along.min(), along.max()


def _is_elongated(pixels: np.ndarray) -> bool:
    start, end = _extent(pixels, *_principal_axis(pixels))
    length = end - start
    return length >= MIN_LENGTH_PX and length**2 >= MIN_ELONGATION * len(pixels)


def _belongs(part: np.ndarray, spine: np.ndarray, center: np.ndarray, direction: np.ndarray):
    """Liegt der Fleck in der Verlängerung des länglichen Stücks?"""
    reach = max(JOIN_DISTANCE_PX, np.sqrt(len(part)) / 2)
    if abs(np.median(_across(part, center, direction))) > reach:
        return False
    start, end = _extent(spine, center, direction)
    low, high = _extent(part, center, direction)
    return max(low - end, start - high) <= MAX_GAP_PX


def _continues(first: np.ndarray, second: np.ndarray) -> bool:
    """Bilden zwei für sich zu kurze Flecken zusammen ein Stück Schaft?"""
    both = np.vstack([first, second])
    if not _is_elongated(both):
        return False
    center, direction = _principal_axis(both)
    start, end = _extent(first, center, direction)
    low, high = _extent(second, center, direction)
    return max(low - end, start - high) <= MAX_FRAGMENT_GAP_PX and all(
        abs(_principal_axis(part)[1] @ direction) >= MIN_ALIGNMENT for part in (first, second)
    )


def _toward_tip(
    center: np.ndarray, direction: np.ndarray, calibration: Calibration
) -> np.ndarray | None:
    """Richtung zur Spitze gedreht, None wenn ein steckender Dart nicht so liegen kann."""
    # Die Flights ragen zur Kamera
    match = -(direction @ calibration.dart_direction(center))
    if abs(match) < MIN_DIRECTION_MATCH:
        return None
    return direction if match > 0 else -direction


def _with_fragments(
    blob: np.ndarray, parts: list[np.ndarray], calibration: Calibration
) -> tuple[np.ndarray, np.ndarray]:
    """Fleck ohne länglichen Kern, etwa Flights: dazu die Stücke des Schafts davor.

    Ist der Schaft teils verdeckt, gibt die Richtung die Achse vor, in der die meisten Pixel
    liegen, bei Gleichstand die mittlere davon.
    """
    center = blob.mean(axis=0)
    expected = -calibration.dart_direction(center)
    found = []
    degrees = range(-MAX_SHAFT_SEARCH_DEGREES, MAX_SHAFT_SEARCH_DEGREES + 1, SEARCH_STEP_DEGREES)
    for angle in np.radians(degrees):
        turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
        direction = turn @ expected
        ahead = [
            part
            for part in parts
            if (part.mean(axis=0) - center) @ direction > 0
            and np.median(np.abs(_across(part, center, direction))) <= JOIN_DISTANCE_PX
            and _extent(part, center, direction)[0] - _extent(blob, center, direction)[1]
            <= MAX_GAP_PX
        ]
        found.append((sum(len(part) for part in ahead), ahead, direction))
    most = max(f[0] for f in found)
    ties = [f for f in found if f[0] == most]
    size, ahead, direction = ties[len(ties) // 2]
    if not size:
        return blob, _principal_axis(blob)[1]
    return np.vstack([blob, *ahead]), direction


def _parts(mask: np.ndarray) -> list[np.ndarray]:
    """Pixel je Fleck, der groß genug ist, um zum Dart zu gehören."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    found = []
    for label in range(1, count):
        left, top, width, height, area = stats[label]
        if area >= MIN_PART_PX:
            # Nur im Rechteck des Flecks suchen, nicht im ganzen Bild
            rows, cols = np.nonzero(labels[top : top + height, left : left + width] == label)
            found.append(np.c_[cols + left, rows + top].astype(float))
    return found


def _touches(pixels: np.ndarray, target: np.ndarray) -> bool:
    cols, rows = pixels.astype(int).T
    return bool(target[rows, cols].any())


def _hides_shaft(pixels: np.ndarray, calibration: Calibration) -> bool:
    """Überwiegend breit und vorn kein Schaft, etwa Flights: seine Achse ist nicht die des Darts."""
    center, direction = _principal_axis(pixels)
    widths = _slices(pixels, center, _toward_tip(center, direction, calibration))[2]
    if np.median(widths) <= MAX_SHAFT_WIDTH_PX:
        return False
    # Vom Spitzenende her bis zur ersten breiten Stelle
    ahead = np.argmax(widths[::-1] > MAX_SHAFT_WIDTH_PX)
    return ahead * SLICE_PX < MIN_LENGTH_PX


def _barrel_ahead(blob: np.ndarray, spines: list[np.ndarray], calibration: Calibration) -> bool:
    """Liegt der Fleck schräg zur Dartrichtung, vor ihm aber mehrere Stücke darin?

    Dann ist seine Linie nicht die Achse, etwa beim Flügelrand vor einem Barrel, das ein steckender
    Dart zerteilt. Ein einzelnes Stück kann auch vom steckenden Dart stammen.
    """

    def aligned(pixels: np.ndarray) -> bool:
        center, direction = _principal_axis(pixels)
        return abs(direction @ calibration.dart_direction(center)) >= MIN_ALIGNMENT

    if aligned(blob):
        return False
    ahead = [
        pixels
        for pixels in spines
        if aligned(pixels) and len(_with_fragments(blob, [pixels], calibration)[0]) > len(blob)
    ]
    return len(ahead) >= MIN_BARREL_PIECES


def _dart_pixels(
    blobs: list[np.ndarray], target: np.ndarray, calibration: Calibration, rest: bool
) -> tuple[np.ndarray, np.ndarray] | None:
    """Pixel des Darts und seine Richtung: größte Gruppe von Flecken, die ins Ziel reicht."""

    def is_possible(pixels: np.ndarray) -> bool:
        return _toward_tip(*_principal_axis(pixels), calibration) is not None

    parts = [(pixels, _touches(pixels, target)) for pixels in blobs]
    # Nur was das Ziel berührt, gibt die Richtung vor: sonst führt Bewegung im Hintergrund
    spines = [
        pixels for pixels, hits in parts if hits and _is_elongated(pixels) and is_possible(pixels)
    ]
    if not spines:
        spines = [
            np.vstack([first, second])
            for (first, hits), (second, also_hits) in combinations(parts, 2)
            if (hits or also_hits)
            and _continues(first, second)
            and is_possible(np.vstack([first, second]))
        ]

    def group(spine: np.ndarray, extend: bool):
        """Fleck mit dem, was in seiner Verlängerung liegt, None wenn das kein Dart ist."""
        center, direction = _principal_axis(spine)
        members = [
            (pixels, hits)
            for pixels, hits in parts
            if pixels is spine or (extend and _belongs(pixels, spine, center, direction))
        ]
        pixels = np.vstack([pixels for pixels, _ in members])
        if len(pixels) >= MIN_DART_PX and any(hits for _, hits in members):
            return pixels, direction

    groups = []
    for spine in spines or [pixels for pixels, _ in parts if is_possible(pixels)]:
        found = group(spine, bool(spines))
        # Aus zwei Stücken zusammengesetzt, zählte _with_fragments sie doppelt
        single = any(spine is pixels for pixels, _ in parts)
        if found and (
            not spines
            or single
            and (_hides_shaft(spine, calibration) or _barrel_ahead(spine, spines, calibration))
        ):
            extended = _with_fragments(spine, [p for p, _ in parts], calibration)
            # Ohne Stücke davor bleibt, was zum länglichen Fleck gehört
            if not spines or len(extended[0]) > len(spine):
                found = extended
        groups.append(found)
    if rest and not any(groups):
        # Vom Schaft erreicht nur ein kleiner Rest das Ziel: dann gilt das Stück davor
        groups = [
            group(pixels, True)
            for pixels, _ in parts
            if _is_elongated(pixels) and is_possible(pixels)
        ]
    return max(filter(None, groups), key=lambda g: len(g[0]), default=None)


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


def _refined(centers: np.ndarray, used: np.ndarray) -> np.ndarray:
    """Passt die Linie an `used` an und nimmt dazu, was nah an ihr liegt."""
    for _ in range(3):
        center, direction = _principal_axis(used)
        kept = centers[np.abs(_across(centers, center, direction)) <= OUTLIER_PX]
        if len(kept) < MIN_SHAFT_SLICES:
            break
        used = kept
    return used


def _consensus(centers: np.ndarray) -> np.ndarray:
    """Größte Gruppe von Scheibchen auf einer Geraden durch zwei von ihnen."""
    first, second = np.triu_indices(len(centers), 1)
    way = centers[second] - centers[first]
    length = np.linalg.norm(way, axis=1)
    # Zu nah beieinander: die Richtung wäre Zufall
    apart = length >= MIN_LENGTH_PX / 2
    if not apart.any():
        return centers
    first, way, length = first[apart], way[apart], length[apart]
    normals = np.c_[-way[:, 1], way[:, 0]] / length[:, None]
    offsets = (centers[first] * normals).sum(axis=1)
    near = np.abs(centers @ normals.T - offsets) <= CONSENSUS_PX
    best = centers[near[:, near.sum(axis=0).argmax()]]
    return best if len(best) >= MIN_SHAFT_SLICES else centers


def _shaft_points(centers: np.ndarray) -> np.ndarray:
    """Mitten der schmalen Scheibchen, die auf dem Schaft liegen."""
    used = _refined(centers, centers)
    if len(used) < MIN_SUPPORT_SLICES:
        other = _refined(centers, _consensus(centers))
        if len(other) > len(used):
            return other
    return used


def _shaft_slices(
    centers: np.ndarray, widths: np.ndarray, direction: np.ndarray, calibration: Calibration
) -> np.ndarray:
    """Mitten der schmalen Scheibchen auf Schaft und Barrel.

    Die hinteren entfallen, wenn sie der Linie davor widersprechen. Ist davor zu wenig für diesen
    Vergleich, enden Schaft und Barrel an der ersten breiten Stelle.
    """
    toward_tip = direction if direction @ calibration.dart_direction(centers[0]) < 0 else -direction
    along = centers @ toward_tip
    narrow = widths <= MAX_SHAFT_WIDTH_PX
    front = narrow & (along.max() - along <= SHAFT_POSITION * np.ptp(along))
    rear = narrow & ~front
    if front.sum() < MIN_FRONT_SLICES:
        ahead = along > along[~narrow].max(initial=-np.inf)
        # Ein kürzeres Stück davor ist eher ein Rest neben einem steckenden Dart
        long_enough = ahead.sum() * SLICE_PX >= MIN_LENGTH_PX
        if long_enough and (narrow & ~ahead).sum() >= MIN_SHAFT_SLICES:
            line = _principal_axis(_shaft_points(centers[ahead]))
            if _toward_tip(*line, calibration) is not None:
                return centers[ahead]
    elif rear.any():
        line = _principal_axis(_shaft_points(centers[front]))
        if np.median(np.abs(_across(centers[rear], *line))) > MAX_REAR_OFFSET_PX:
            return centers[front]
    return centers[narrow]


def _fit(
    parts: list[np.ndarray], calibration: Calibration, disc: np.ndarray, margin: int, rest: bool
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Pixel des Darts, sichtbares Spitzenende und Richtung dorthin."""
    # Weiter außen nur, wenn innen nichts ist: neben der Wertung, dann knapp neben der Scheibe
    targets = (disc_mask(calibration, TIP_RADIUS_MM), disc, _widened(disc, margin))
    # Ein Rest, der das Ziel erreicht, zählt erst, wenn keine Weite sonst etwas findet
    found = next(
        (
            found
            for with_rest in ((False, True) if rest else (False,))
            for target in targets
            if (found := _dart_pixels(parts, target, calibration, with_rest))
        ),
        None,
    )
    if found is None:
        return None
    pixels, direction = found
    center = pixels.mean(axis=0)
    positions, centers, widths = _slices(pixels, center, direction)
    if np.ptp(positions) < MIN_LENGTH_PX:
        return None
    narrow = _shaft_slices(centers, widths, direction, calibration)
    if len(narrow) >= MIN_SHAFT_SLICES:
        center, direction = _principal_axis(_shaft_points(narrow))
    direction = _toward_tip(center, direction, calibration)
    if direction is None:
        return None
    tip = center + ((pixels - center) @ direction).max() * direction
    return pixels, tip, direction


def _wide_ahead(pixels: np.ndarray, tip: np.ndarray, direction: np.ndarray) -> bool:
    """Liegt, was weit neben der Linie ist, vorn? Dann sind es nicht die Flights an ihrem Ende."""
    back = (tip - pixels) @ direction
    wide = np.abs(_across(pixels, tip, direction)) > MAX_SHAFT_WIDTH_PX / 2
    return wide.any() and np.median(back[wide]) < MIN_WIDE_POSITION * back.max()


def _without_wide_areas(mask: np.ndarray) -> np.ndarray:
    """Nur Schaft und Barrel, Flights und andere Flächen fallen weg."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (WIDE_AREA_PX, WIDE_AREA_PX))
    thin = mask & (1 - cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel))
    return cv2.morphologyEx(thin, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def find_dart_axis(
    before: np.ndarray,
    after: np.ndarray,
    calibration: Calibration,
    empty: np.ndarray | None = None,
    threshold: int = DIFF_THRESHOLD,
) -> ImageLine | None:
    """Linie entlang der Dartachse, der zweite Punkt ist das sichtbare Spitzenende.

    Mit dem Bild der leeren Scheibe `empty` zählen bereits steckende Darts nicht mit.
    """
    changed = change_mask(before, after, threshold)
    disc = disc_mask(calibration, board.BOARD_RADIUS)
    if changed[disc].mean() > MAX_CHANGED_SHARE:
        return None
    if empty is not None:
        changed = _without_stuck_darts(changed, empty, before, after, disc, threshold)
    parts = _parts(changed)
    # Liegt ein Fleck in der Scheibe, ist weiter außen eher Bewegung im Hintergrund
    on_board = any(_touches(part, disc) for part in parts)
    margin = EDGE_MARGIN_PX if on_board else CLEAR_BOARD_MARGIN_PX
    found = _fit(parts, calibration, disc, margin, rest=True)
    if found is None:
        return None
    if _wide_ahead(*found):
        thin = _parts(_without_wide_areas(changed))
        found = _fit(thin, calibration, disc, margin, rest=False) or found
    _, tip, direction = found
    tail = tip - LINE_LENGTH_PX * direction
    return (float(tail[0]), float(tail[1])), (float(tip[0]), float(tip[1]))
