"""Umrechnung zwischen Kamerabild und Scheibe aus 4 Klicks, verfeinert an den Drähten.

Dazu der Abgleich mit dem Kalibrierbild: Welche Kamera ist welche, hat sie sich bewegt?
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache

import cv2
import numpy as np

from finn_gewinnt.cameras.source import CameraError
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint

ImagePoint = tuple[float, float]
ImageLine = tuple[ImagePoint, ImagePoint]
BoardLine = tuple[BoardPoint, BoardPoint]

# Klickpunkte am äußeren Triple-Rand: Drähte 20/1, 6/10, 3/19, 11/14
CLICK_DEGREES = (9.0, 99.0, 189.0, 279.0)
CLICK_NAMES = ("20/1", "6/10", "3/19", "11/14")
MIN_CLICK_AREA_PX = 5000.0

# Durchgänge der Feinanpassung: (Suchfenster quer zum Draht, größter Radius), in mm.
# Die Klicks liegen am Triple-Ring, außerhalb davon ist die grobe Umrechnung am ungenauesten.
# Bleibt ein Plan am falschen Draht hängen, folgt der nächste.
_INNER = 110.0
_ALL = board.BOARD_RADIUS
REFINE_PLANS = tuple(
    tuple((w, _INNER) for w in inner) + tuple((w, _ALL) for w in outer)
    for inner, outer in (
        ((6, 5, 4, 3), (6, 5, 4, 3, 2, 1.5, 1.5)),
        ((6, 4, 3, 2), (4, 3, 2, 1.5, 1.5)),
        ((), (6, 5, 4, 3, 2, 1.5, 1.5, 1.5)),
    )
)
CHECK_WINDOW_MM = 1.5
PROFILE_STEP_MM = 0.25
# Beide Kanten eines Drahts liegen in diesem Abstand zur stärksten
WIRE_HALF_WIDTH_MM = 1.5
MIN_EDGE_STRENGTH = 8.0  # Grauwerte je Schritt, über 3 Farbkanäle
# Abweichung, ab der ein Messpunkt weniger zählt
HUBER_MM = 0.7
MAX_FIT_ERROR_MM = 1.0  # Median
# Anteil der sichtbaren Messstellen mit Kante: bei passender Anpassung über 0,9
MIN_EDGE_SHARE = 0.9
GOOD_EDGE_SHARE = 0.94
# Weniger Kanten lassen keine Ausgleichsrechnung zu
MIN_FIT_POINTS = 100
# Mittlerer Unterschied Rot/Grün der Ringfelder, negativ bei falschem Draht
MIN_COLOR_MATCH = 60.0

# Abgleich mit dem Kalibrierbild: Ausschnitt um jede Marke und Suchweite je Richtung
PATCH_HALF_PX = 15
SEARCH_PX = 40
MIN_PATCH_CORRELATION = 0.6
RANSAC_PX = 3.0
MIN_MARKS = 8
# Anteil wiedergefundener Marken: richtige Kamera über 0,65 (auch mit Hand davor), fremde unter 0,15
MIN_MARK_SHARE = 0.4
# Unbewegt bleibt es unter 0,5 px, 1 px sind etwa 0,5 mm
MAX_SHIFT_PX = 3.0
# Mitte des Zahlenrings, in mm
NUMBER_RADIUS = 185.0


class CalibrationError(CameraError):
    pass


def _transform(matrix: np.ndarray, points: np.ndarray) -> np.ndarray:
    q = np.c_[points, np.ones(len(points))] @ matrix.T
    return q[:, :2] / q[:, 2:]


@dataclass(frozen=True)
class Calibration:
    """Ohne Linsenausgleich: an den Testbildern bringt er keine messbare Verbesserung."""

    board_to_image: np.ndarray  # Homografie 3x3
    size: tuple[int, int]  # Breite, Höhe

    def project(self, points: np.ndarray) -> np.ndarray:
        """Scheibe (N, 2) in mm nach Bild (N, 2) in Pixel."""
        return _transform(self.board_to_image, points)

    def unproject(self, pixels: np.ndarray) -> np.ndarray:
        """Bild (N, 2) in Pixel nach Scheibe (N, 2) in mm."""
        return _transform(np.linalg.inv(self.board_to_image), pixels)

    def point_to_board(self, point: ImagePoint) -> BoardPoint:
        x, y = self.unproject(np.array([point]))[0]
        return BoardPoint(float(x), float(y))

    def to_board(self, line: ImageLine) -> BoardLine:
        return self.point_to_board(line[0]), self.point_to_board(line[1])

    def _camera(self) -> tuple[float, np.ndarray]:
        """Brennweite in Pixel und Scheibennormale in Kamerakoordinaten, Vorzeichen offen.

        Geschätzt aus der Homografie: Hauptpunkt in der Bildmitte, quadratische Pixel.
        """
        width, height = self.size
        center = np.array([[1, 0, -width / 2], [0, 1, -height / 2], [0, 0, 1]])
        h1, h2 = (center @ self.board_to_image)[:, :2].T
        (a1, w1), (a2, w2) = (h1[:2], h1[2]), (h2[:2], h2[2])
        # Beide Achsen der Scheibe sind im Raum senkrecht und gleich lang, g = 1/f²
        factors = np.array([a1 @ a2, a1 @ a1 - a2 @ a2])
        rest = np.array([w1 * w2, w1**2 - w2**2])
        focal = 1 / np.sqrt(-(factors @ rest) / (factors @ factors))
        normal = np.cross(np.r_[a1 / focal, w1], np.r_[a2 / focal, w2])
        return float(focal), normal / np.linalg.norm(normal)

    def camera_position(self) -> np.ndarray | None:
        """Ort der Kamera in Scheiben-mm, None wenn die Homografie keine Brennweite festlegt."""
        with np.errstate(divide="ignore", invalid="ignore"):
            focal, _ = self._camera()
        if not np.isfinite(focal):
            return None
        width, height = self.size
        intrinsic = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]])
        pose = np.linalg.solve(intrinsic, self.board_to_image)
        pose /= np.linalg.norm(pose[:, :2], axis=0).mean()
        # Die Scheibe liegt vor der Kamera
        first, second, translation = (pose if pose[2, 2] > 0 else -pose).T
        u, _, vt = np.linalg.svd(np.column_stack([first, second, np.cross(first, second)]))
        return -(u @ vt).T @ translation

    def dart_direction(self, pixel: ImagePoint) -> np.ndarray:
        """Einheitsvektor im Bild von der Spitze zu den Flights.

        Gilt für einen Dart, der bei `pixel` senkrecht in der Scheibe steckt.
        """
        focal, normal = self._camera()
        offset = np.array(pixel) - np.array(self.size) / 2
        # Die Flights liegen auf der Seite der Kamera
        if normal @ np.r_[offset / focal, 1] > 0:
            normal = -normal
        direction = focal * normal[:2] - normal[2] * offset
        return direction / np.linalg.norm(direction)


def _xy(points: Sequence[BoardPoint]) -> np.ndarray:
    return np.array([(p.x, p.y) for p in points])


def _check_clicks(clicks: np.ndarray, size: tuple[int, int]) -> None:
    if clicks.shape != (len(CLICK_DEGREES), 2):
        raise CalibrationError(f"Es braucht {len(CLICK_DEGREES)} Klicks.")
    if (clicks < 0).any() or (clicks >= size).any():
        raise CalibrationError("Ein Klick liegt außerhalb des Bilds.")
    edges = np.roll(clicks, -1, axis=0) - clicks
    following = np.roll(edges, -1, axis=0)
    turns = edges[:, 0] * following[:, 1] - edges[:, 1] * following[:, 0]
    order = ", ".join(CLICK_NAMES)
    # y zeigt im Bild nach unten: positive Drehung ist der Uhrzeigersinn
    if (turns < 0).all():
        raise CalibrationError(f"Klicks laufen gegen den Uhrzeigersinn. Reihenfolge: {order}.")
    if not (turns > 0).all():
        raise CalibrationError(f"Klicks bilden kein Viereck. Reihenfolge: {order}.")
    x, y = clicks.T
    area = abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
    if area < MIN_CLICK_AREA_PX:
        raise CalibrationError("Die Klicks liegen zu dicht beieinander.")


@cache
def _wire_samples() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Punkte auf den Drähten, ihre Normalen und der Ringradius (0 bei Speichen)."""
    points, normals, radii = [], [], []
    wires = np.arange(board.SECTOR_DEGREES / 2, 360, board.SECTOR_DEGREES)
    # Abstand zu Kreuzungen, damit nur eine Kante im Suchfenster liegt
    spokes = [
        *np.arange(28, 92, 6),
        *np.arange(115, 156, 6),
    ]
    for degrees in wires:
        tangent = _xy([board.polar(1, degrees + 90)])[0]
        for radius in spokes:
            points.append(board.polar(radius, degrees))
            normals.append(tangent)
            radii.append(0.0)
    rings = (
        board.OUTER_BULL_RADIUS,
        board.TRIPLE_INNER_RADIUS,
        board.TRIPLE_OUTER_RADIUS,
        board.DOUBLE_INNER_RADIUS,
        board.DOUBLE_OUTER_RADIUS,
    )
    for radius in rings:
        for degrees in wires:
            for offset in (4.0, 6.5, 9.0, 11.5, 14.0):
                point = board.polar(radius, degrees + offset)
                points.append(point)
                normals.append(np.array([point.x, point.y]) / radius)
                radii.append(radius)
    return _xy(points), np.array(normals), np.array(radii)


def _find_edges(
    image: np.ndarray, calibration: Calibration, window: float
) -> tuple[np.ndarray, np.ndarray, float]:
    """Sucht quer zu jedem Draht die Kante.

    Liefert Bildpunkte, deren Index und den Anteil der im Bild sichtbaren Stellen mit Kante.
    """
    points, normals, _ = _wire_samples()
    offsets = np.arange(-window - 1, window + 1 + PROFILE_STEP_MM / 2, PROFILE_STEP_MM)
    samples = points[:, None] + offsets[None, :, None] * normals[:, None]
    pixels = calibration.project(samples.reshape(-1, 2)).reshape(samples.shape).astype(np.float32)
    profiles = cv2.remap(image, pixels[..., 0], pixels[..., 1], cv2.INTER_LINEAR).astype(float)
    inside = ((pixels >= 0) & (pixels <= np.array(calibration.size) - 1)).all(axis=(1, 2))
    smooth = (profiles[:, :-2] + 2 * profiles[:, 1:-1] + profiles[:, 2:]) / 4
    gradient = np.linalg.norm(smooth[:, 2:] - smooth[:, :-2], axis=2) / 2
    positions = offsets[2:-2]
    # Kanten nahe der Erwartung bevorzugen
    weighted = gradient * np.exp(-((positions / window) ** 2))
    weighted[:, np.abs(positions) > window] = 0
    peak = weighted.argmax(axis=1)
    near = np.abs(positions[None] - positions[peak][:, None]) <= WIRE_HALF_WIDTH_MM
    power = np.where(near, gradient**2, 0)
    shift = (power * positions).sum(1) / np.maximum(power.sum(1), 1e-9)
    found = inside & (gradient[np.arange(len(peak)), peak] >= MIN_EDGE_STRENGTH)
    found &= np.abs(positions[peak]) < window - PROFILE_STEP_MM
    index = np.flatnonzero(found)
    measured = points[index] + shift[index, None] * normals[index]
    return calibration.project(measured), index, len(index) / max(inside.sum(), 1)


def _residuals(calibration: Calibration, pixels: np.ndarray, index: np.ndarray) -> np.ndarray:
    """Abstand der Messpunkte zu ihrem Draht in mm."""
    points, normals, radii = (a[index] for a in _wire_samples())
    measured = calibration.unproject(pixels)
    spoke = ((measured - points) * normals).sum(1)
    ring = np.linalg.norm(measured, axis=1) - radii
    return np.where(radii > 0, ring, spoke)


def _fit(calibration: Calibration, pixels: np.ndarray, index: np.ndarray) -> Calibration:
    """Robuste Ausgleichsrechnung (Levenberg-Marquardt) über die Homografie."""
    start = calibration.board_to_image / calibration.board_to_image[2, 2]
    scale = np.maximum(np.abs(start), [[0.1, 0.1, 10], [0.1, 0.1, 10], [1e-4, 1e-4, 1]])

    def build(params: np.ndarray) -> Calibration:
        delta = np.append(params[:8], 0).reshape(3, 3)
        return Calibration(start + delta * scale, calibration.size)

    params, damping = np.zeros(8), 1e-3
    for _ in range(10):
        r = _residuals(build(params), pixels, index)
        weight = np.sqrt(np.minimum(1, HUBER_MM / np.maximum(np.abs(r), 1e-9)))
        steps = np.eye(8) * 1e-6
        jacobian = np.column_stack(
            [(_residuals(build(params + s), pixels, index) - r) / 1e-6 for s in steps]
        )
        jw, rw = jacobian * weight[:, None], r * weight
        normal = jw.T @ jw
        step = np.linalg.solve(normal + damping * np.diag(np.diag(normal) + 1e-9), -jw.T @ rw)
        new = _residuals(build(params + step), pixels, index) * weight
        if (new**2).sum() < (rw**2).sum():
            params, damping = params + step, damping / 10
        else:
            damping *= 10
    return build(params)


def _color_match(image: np.ndarray, calibration: Calibration) -> float:
    """Positiv, wenn Triple und Double an der erwarteten Stelle rot und grün sind."""
    values = []
    radii = [
        (board.TRIPLE_INNER_RADIUS + board.TRIPLE_OUTER_RADIUS) / 2,
        (board.DOUBLE_INNER_RADIUS + board.DOUBLE_OUTER_RADIUS) / 2,
    ]
    for radius in radii:
        points = _xy(
            [board.polar(radius, i * board.SECTOR_DEGREES) for i in range(len(board.SECTORS))]
        )
        pixels = calibration.project(points).astype(np.float32)
        colors = cv2.remap(image, pixels[:, :1], pixels[:, 1:], cv2.INTER_LINEAR)[:, 0]
        width, height = calibration.size
        inside = ((pixels >= 0) & (pixels <= (width - 1, height - 1))).all(1)
        # 20 ist rot, danach abwechselnd grün und rot
        sign = np.where(np.arange(len(points)) % 2, -1, 1)
        red_minus_green = colors[:, 2].astype(int) - colors[:, 1]
        values.extend((sign * red_minus_green)[inside])
    return float(np.mean(values)) if values else 0.0


def _click_targets() -> np.ndarray:
    return _xy([board.polar(board.TRIPLE_OUTER_RADIUS, d) for d in CLICK_DEGREES])


def click_points(calibration: Calibration) -> list[list[float]]:
    """Wo im Bild die 4 Klicks liegen."""
    return calibration.project(_click_targets()).tolist()


def from_clicks(clicks: Sequence[ImagePoint], size: tuple[int, int]) -> Calibration:
    """Grobe Umrechnung allein aus den 4 Klicks."""
    pixels = np.array(clicks, float)
    _check_clicks(pixels, size)
    targets = _click_targets()
    matrix = cv2.getPerspectiveTransform(targets.astype(np.float32), pixels.astype(np.float32))
    return Calibration(matrix, size)


def _refine(
    image: np.ndarray, calibration: Calibration, plan: Sequence[tuple[float, float]]
) -> tuple[Calibration, float]:
    """Passt nach Plan an und liefert dazu den Anteil gefundener Kanten."""
    radius = np.linalg.norm(_wire_samples()[0], axis=1)
    for window, max_radius in plan:
        pixels, index, _ = _find_edges(image, calibration, window)
        used = radius[index] <= max_radius
        if used.sum() < MIN_FIT_POINTS:
            break
        calibration = _fit(calibration, pixels[used], index[used])
    return calibration, _find_edges(image, calibration, CHECK_WINDOW_MM)[2]


def calibrate(image: np.ndarray, clicks: Sequence[ImagePoint]) -> Calibration:
    """Umrechnung aus 4 Klicks, verfeinert an den Drähten im Bild."""
    height, width = image.shape[:2]
    rough = from_clicks(clicks, (width, height))
    best, best_share = rough, -1.0
    for plan in REFINE_PLANS:
        calibration, share = _refine(image, rough, plan)
        if share > best_share:
            best, best_share = calibration, share
        if share >= GOOD_EDGE_SHARE:
            break
    _check_result(image, best)
    return best


def _check_result(image: np.ndarray, calibration: Calibration) -> None:
    pixels, index, share = _find_edges(image, calibration, CHECK_WINDOW_MM)
    if (
        share < MIN_EDGE_SHARE
        or np.median(np.abs(_residuals(calibration, pixels, index))) > MAX_FIT_ERROR_MM
    ):
        raise CalibrationError(
            "Die Drähte passen nicht zu den Klicks. Die 4 Punkte am äußeren Rand des "
            "Triple-Rings neu anklicken."
        )
    if _color_match(image, calibration) < MIN_COLOR_MATCH:
        raise CalibrationError(
            "Die Ringfarben passen nicht. Wurde beim richtigen Draht begonnen? "
            f"Reihenfolge: {', '.join(CLICK_NAMES)}."
        )


@cache
def _marks() -> np.ndarray:
    """Feste Merkmale der Scheibe: Drahtkreuzungen und Zahlen."""
    radii = (
        board.OUTER_BULL_RADIUS,
        board.TRIPLE_INNER_RADIUS,
        board.TRIPLE_OUTER_RADIUS,
        board.DOUBLE_INNER_RADIUS,
        board.DOUBLE_OUTER_RADIUS,
    )
    wires = np.arange(board.SECTOR_DEGREES / 2, 360, board.SECTOR_DEGREES)
    numbers = np.arange(0, 360, board.SECTOR_DEGREES)
    points = [board.polar(r, d) for r in radii for d in wires]
    return _xy(points + [board.polar(NUMBER_RADIUS, d) for d in numbers])


@dataclass(frozen=True)
class Alignment:
    """Wie gut ein Bild zum Kalibrierbild passt."""

    share: float  # Anteil der Marken, die gemeinsam wiedergefunden wurden
    shift_px: float  # typische Verschiebung der Marken

    @property
    def matches(self) -> bool:
        """Dieselbe Kamera, womöglich leicht verschoben."""
        return self.share >= MIN_MARK_SHARE

    @property
    def moved(self) -> bool:
        return not self.matches or self.shift_px > MAX_SHIFT_PX


NO_ALIGNMENT = Alignment(0.0, float("inf"))


def align(reference: np.ndarray, image: np.ndarray, calibration: Calibration) -> Alignment:
    """Sucht die Marken des Kalibrierbilds im Bild. Verdeckte fallen als Ausreißer heraus."""
    reference, image = (cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in (reference, image))
    height, width = reference.shape
    marks = calibration.project(_marks())
    half, reach = PATCH_HALF_PX, PATCH_HALF_PX + SEARCH_PX
    usable, before, after = 0, [], []
    for x, y in marks.round().astype(int):
        if not (half <= x < width - half and half <= y < height - half):
            continue
        patch = reference[y - half : y + half + 1, x - half : x + half + 1]
        # Schwarz liegt außerhalb des gespeicherten Zuschnitts
        if not patch.all():
            continue
        usable += 1
        x0, y0 = max(x - reach, 0), max(y - reach, 0)
        window = image[y0 : y + reach + 1, x0 : x + reach + 1]
        found = cv2.matchTemplate(window, patch, cv2.TM_CCOEFF_NORMED)
        _, correlation, _, (fx, fy) = cv2.minMaxLoc(found)
        if correlation >= MIN_PATCH_CORRELATION:
            before.append((x, y))
            after.append((x0 + fx + half, y0 + fy + half))
    if len(before) < MIN_MARKS:
        return NO_ALIGNMENT
    transform, inliers = cv2.estimateAffinePartial2D(
        np.float32(before),
        np.float32(after),
        method=cv2.RANSAC,
        ransacReprojThreshold=RANSAC_PX,
    )
    if transform is None:
        return NO_ALIGNMENT
    moved = marks @ transform[:, :2].T + transform[:, 2]
    shift = np.median(np.linalg.norm(moved - marks, axis=1))
    return Alignment(float(inliers.sum()) / usable, float(shift))


def match_cameras(
    references: Mapping[str, np.ndarray],
    calibrations: Mapping[str, Calibration],
    images: Mapping[str, np.ndarray],
) -> dict[str, str] | None:
    """Je kalibrierter Kamera der Schlüssel ihres Bilds, None wenn nicht eindeutig."""
    pairs = [
        (name, key)
        for name, reference in references.items()
        for key, image in images.items()
        if align(reference, image, calibrations[name]).matches
    ]
    matched = dict(pairs)
    unique = len(pairs) == len(matched) == len(set(matched.values())) == len(references)
    return matched if unique else None
