"""Aufnahmen mit 3 Darts planen: gezielt je Problemfall oder verteilt wie die echten Würfe.

`plan_case` und `plan_real` liefern zu einem Startwert immer denselben `PlannedThrow`.
Kamerapositionen sind Punkte (x, y, z) in Scheiben-mm, z aus der Scheibe heraus.

Durchdringung: Spitze, Barrel und Schaft eines Darts berühren weder Spitze, Barrel und Schaft
noch die Flights eines anderen. Flights untereinander dürfen sich überschneiden, echte geben nach.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import cache, partial
from pathlib import Path

import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint, boundary_distance, score_at
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.placement import Placement
from finn_gewinnt.vision.scene import recognize
from tools.synth.dart_mesh import build_parts
from tools.synth.model import DartSpec

CASES = ("eng", "verdeckt", "rand", "draht", "geneigt", "angestoßen")
DARTS = 3

# eng: Abstand zum nächsten früheren Dart
CLOSE_MM = 15.0
# verdeckt: Anteil von Spitze, Barrel und Schaft des letzten Darts, den eine Kamera nicht sieht
MIN_HIDDEN_SHARE = 0.4
HIDDEN_REACH_MM = 45.0  # Abstand zu einem steckenden Dart, in dem gesucht wird
# rand: Abstand zur Mitte, vom Double-Ring bis in den Zahlenring
EDGE_MIN_RADIUS = board.DOUBLE_INNER_RADIUS
EDGE_MAX_RADIUS = board.BOARD_RADIUS - 5.0
# Kein Dart näher an der Drahtmitte, dort ist der Draht selbst und kein Feld
WIRE_MIN_MM = 0.5
# draht: höchster Abstand zur Drahtmitte
WIRE_MM = 2.0
# geneigt: Grad gegen die Scheibennormale, echte Darts bleiben meist unter 35
STEEP_TILT = (35.0, 50.0)
# angestoßen: Drehung der Achse um den Einstich, Abstand zum stoßenden Dart
PUSH_DEGREES = (3.0, 12.0)
PUSH_REACH_MM = 20.0

# Wo die Neigung nicht den Fall ausmacht, wie bei den echten Würfen: Flights Richtung 20
NORMAL_TILT = (10.0, 35.0)
NORMAL_LEAN = (30.0, 20.0)  # Mittel und Streuung
# wie echt: Streuung um die echten Werte
POINT_JITTER_MM = 2.0
TILT_JITTER = 2.0
LEAN_JITTER = 5.0
# Bis WIRE_MM bleibt der Abstand zum Draht in Stufen dieser Breite erhalten
WIRE_STEP_MM = 0.5

# Neigung aus Achsen schätzen: ab diesem Winkel zwischen den Bedingungen und bis zu diesen Grenzen
MIN_SINE = 0.25
MAX_FIT_ERROR = 0.1  # Median, Tangens der Neigung
MAX_REAL_TILT = 55.0

SAMPLE_MM = 1.0
ATTEMPTS = 200
RESTARTS = 200


@dataclass(frozen=True)
class Push:
    dart: int  # Index des angestoßenen Darts
    by: int  # Index des Darts, der ihn anstößt
    after: Placement  # Lage des angestoßenen Darts ab diesem Wurf


@dataclass(frozen=True)
class PlannedThrow:
    case: str | None  # aus CASES, None: wie echt
    placements: tuple[Placement, ...]  # in Wurfreihenfolge, Lage beim Einstich
    push: Push | None = None

    def poses(self, count: int) -> tuple[Placement, ...]:
        """Lagen der ersten `count` Darts, nachdem der `count`-te steckt."""
        poses = list(self.placements[:count])
        if self.push and count > self.push.by:
            poses[self.push.dart] = self.push.after
        return tuple(poses)

    def makes_case(self) -> tuple[bool, ...]:
        """Je Dart, ob er den Problemfall ausmacht, wie echt keiner."""
        numbers = range(len(self.placements))
        if self.case == "eng":
            return tuple(n > 0 for n in numbers)
        if self.case == "verdeckt":
            return tuple(n == numbers[-1] for n in numbers)
        if self.case == "angestoßen":
            return tuple(n == self.push.by for n in numbers)
        return tuple(self.case is not None for _ in numbers)


@dataclass(frozen=True)
class _Body:
    z: np.ndarray  # Stützstellen der Achse von Spitze, Barrel und Schaft
    radius: np.ndarray
    fin_z: np.ndarray  # Umriss eines Flügels
    fin_width: np.ndarray


@cache
def _body(spec: DartSpec) -> _Body:
    parts = build_parts(spec)
    samples = []
    for part in parts:
        if part.material == "flight":
            continue
        z = part.vertices[:, 2]
        steps = max(int(np.ceil((z.max() - z.min()) / SAMPLE_MM)), 1) + 1
        radius = np.hypot(part.vertices[:, 0], part.vertices[:, 1]).max()
        samples += [(value, radius) for value in np.linspace(z.min(), z.max(), steps)]
    z, radius = np.array(samples).T
    fin = next(p for p in parts if p.material == "flight")
    outer = fin.vertices[: len(fin.vertices) // 2]
    return _Body(z, radius, outer[:, 2], np.hypot(outer[:, 0], outer[:, 1]))


def _axis_points(body: _Body, placement: Placement) -> np.ndarray:
    return placement.to_board(np.outer(body.z, (0.0, 0.0, 1.0)))


def _local(placement: Placement, points: np.ndarray) -> np.ndarray:
    """Scheibe (..., 3) nach Körperkoordinaten."""
    return (points - (placement.point.x, placement.point.y, 0.0)) @ placement.rotation()


def _fin_width(body: _Body, z: np.ndarray) -> np.ndarray:
    """Halbe Breite der Flights in Höhe z, -inf außerhalb."""
    return np.interp(z, body.fin_z, body.fin_width, left=-np.inf, right=-np.inf)


def _solid_in_flights(body: _Body, solid: Placement, flights: Placement) -> bool:
    points = _local(flights, _axis_points(body, solid))
    width = _fin_width(body, points[:, 2]) + body.radius
    x, y = np.abs(points[:, 0]), np.abs(points[:, 1])
    return bool((((y < body.radius) & (x < width)) | ((x < body.radius) & (y < width))).any())


def penetrates(spec: DartSpec, first: Placement, second: Placement) -> bool:
    """Siehe Moduldoku."""
    body = _body(spec)
    between = _axis_points(body, first)[:, None] - _axis_points(body, second)[None]
    touching = np.linalg.norm(between, axis=2) < body.radius[:, None] + body.radius[None]
    return bool(
        touching.any()
        or _solid_in_flights(body, first, second)
        or _solid_in_flights(body, second, first)
    )


def _hides(body: _Body, occluder: Placement, camera: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Je Zielpunkt, ob die Strecke zur Kamera den Dart `occluder` trifft."""
    rays = targets - camera
    # Spitze, Barrel, Schaft: Abstand ihrer Achspunkte zur Strecke
    points = _axis_points(body, occluder) - camera
    along = np.clip(rays @ points.T / (rays**2).sum(1)[:, None], 0.0, 1.0)
    distance = np.linalg.norm(points[None] - along[..., None] * rays[:, None], axis=2)
    hidden = (distance < body.radius).any(axis=1)
    # Flights: die Strecke schneidet eine der Ebenen x = 0 oder y = 0 innerhalb des Umrisses
    start = _local(occluder, camera)
    step = _local(occluder, targets) - start
    for plane, other in ((0, 1), (1, 0)):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = -start[plane] / step[:, plane]
            cut = start + t[:, None] * step
        inside = np.abs(cut[:, other]) <= _fin_width(body, cut[:, 2])
        hidden |= (t > 0) & (t < 1) & inside
    return hidden


def hidden_share(
    spec: DartSpec, dart: Placement, stuck: Sequence[Placement], camera: np.ndarray
) -> float:
    """Anteil von Spitze, Barrel und Schaft, den die steckenden Darts für die Kamera verdecken."""
    body = _body(spec)
    targets = _axis_points(body, dart)
    hidden = np.zeros(len(targets), bool)
    for other in stuck:
        hidden |= _hides(body, other, np.asarray(camera, float), targets)
    return float(hidden.mean())


def _angle_between(first: Placement, second: Placement) -> float:
    cosine = first.rotation()[:, 2] @ second.rotation()[:, 2]
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


def _free(spec: DartSpec, candidate: Placement, others: Sequence[Placement]) -> bool:
    return not any(penetrates(spec, candidate, other) for other in others)


def _ring_point(rng: np.random.Generator, inner: float, outer: float) -> BoardPoint:
    """Gleichmäßig auf der Fläche zwischen zwei Radien."""
    radius = np.sqrt(rng.uniform(inner**2, outer**2))
    return board.polar(float(radius), float(rng.uniform(0, 360)))


def _near(rng: np.random.Generator, center: BoardPoint, reach: float) -> BoardPoint:
    offset = _ring_point(rng, 0.0, reach)
    return BoardPoint(center.x + offset.x, center.y + offset.y)


def _placement(rng: np.random.Generator, point: BoardPoint) -> Placement:
    return Placement(
        point,
        float(rng.uniform(*NORMAL_TILT)),
        float(rng.normal(*NORMAL_LEAN) % 360),
        float(rng.uniform(0, 360)),
    )


def _on_board(point: BoardPoint) -> bool:
    return np.hypot(point.x, point.y) <= EDGE_MAX_RADIUS


def _draw(rng: np.random.Generator, case: str, earlier: list[Placement]) -> Placement:
    """Vorschlag für den nächsten Dart, die Bedingung prüft `_fits`."""
    anywhere = board.DOUBLE_OUTER_RADIUS
    other = earlier[rng.integers(len(earlier))] if earlier else None
    if case == "eng" and other:
        return _placement(rng, _near(rng, other.point, CLOSE_MM))
    if case == "verdeckt" and other:
        return _placement(rng, _near(rng, other.point, HIDDEN_REACH_MM))
    if case == "angestoßen" and other:
        return _placement(rng, _near(rng, other.point, PUSH_REACH_MM))
    if case == "rand":
        return _placement(rng, _ring_point(rng, EDGE_MIN_RADIUS, EDGE_MAX_RADIUS))
    if case == "draht":
        point = _ring_point(rng, 0.0, anywhere)
        while not WIRE_MIN_MM <= boundary_distance(point) <= WIRE_MM:
            point = _ring_point(rng, 0.0, anywhere)
        return _placement(rng, point)
    if case == "geneigt":
        # Auch in unüblicher Richtung
        steep = _placement(rng, _ring_point(rng, 0.0, anywhere))
        return replace(steep, tilt=float(rng.uniform(*STEEP_TILT)), lean=float(rng.uniform(0, 360)))
    return _placement(rng, _ring_point(rng, 0.0, anywhere))


def _off_wire(point: BoardPoint) -> bool:
    return boundary_distance(point) >= WIRE_MIN_MM


def _fits(
    spec: DartSpec,
    case: str,
    candidate: Placement,
    earlier: list[Placement],
    cameras: Sequence[np.ndarray],
) -> bool:
    point = candidate.point
    if not (_on_board(point) and _off_wire(point) and _free(spec, candidate, earlier)):
        return False
    if case == "verdeckt" and len(earlier) == DARTS - 1:
        return any(
            hidden_share(spec, candidate, earlier, camera) >= MIN_HIDDEN_SHARE for camera in cameras
        )
    return True


def _push(
    spec: DartSpec, rng: np.random.Generator, placements: list[Placement], by: int
) -> Push | None:
    """Der Dart `by` stößt den nächstliegenden früheren an, der sich um den Einstich dreht."""

    def distance(i: int) -> float:
        a, b = placements[i].point, placements[by].point
        return float(np.hypot(a.x - b.x, a.y - b.y))

    dart = min(range(by), key=distance)
    if distance(dart) > PUSH_REACH_MM:
        return None
    before = placements[dart]
    others = [p for i, p in enumerate(placements) if i != dart]
    for _ in range(ATTEMPTS):
        after = replace(
            before,
            tilt=float(abs(before.tilt + rng.uniform(-1, 1) * PUSH_DEGREES[1])),
            lean=float((before.lean + rng.uniform(-30, 30)) % 360),
        )
        turned = _angle_between(before, after)
        if PUSH_DEGREES[0] <= turned <= PUSH_DEGREES[1] and _free(spec, after, others):
            return Push(dart, by, after)
    return None


def _retry(build: Callable[[], PlannedThrow | None]) -> PlannedThrow:
    for _ in range(RESTARTS):
        planned = build()
        if planned:
            return planned
    raise RuntimeError("Keine Aufnahme ohne Durchdringung gefunden, Grenzen prüfen.")


def _first_fitting(
    draw: Callable[[], Placement], fits: Callable[[Placement], bool]
) -> Placement | None:
    for _ in range(ATTEMPTS):
        candidate = draw()
        if fits(candidate):
            return candidate
    return None


def plan_case(case: str, spec: DartSpec, cameras: Sequence[np.ndarray], seed: int) -> PlannedThrow:
    """Aufnahme zum Problemfall `case` aus CASES."""
    rng = np.random.default_rng([seed, CASES.index(case)])

    def build() -> PlannedThrow | None:
        placements: list[Placement] = []
        for _ in range(DARTS):
            candidate = _first_fitting(
                lambda: _draw(rng, case, placements),
                lambda c: _fits(spec, case, c, placements, cameras),
            )
            if candidate is None:
                return None
            placements.append(candidate)
        if case != "angestoßen":
            return PlannedThrow(case, tuple(placements))
        by = int(rng.integers(1, DARTS))
        push = _push(spec, rng, placements, by)
        return PlannedThrow(case, tuple(placements), push) if push else None

    return _retry(build)


@dataclass(frozen=True)
class RealDart:
    point: BoardPoint
    tilt: float | None  # None: aus den Achsen nicht schätzbar
    lean: float | None


RealTurns = Sequence[tuple[RealDart, ...]]


def camera_position(calibration: Calibration) -> np.ndarray:
    """Grobe Lage der Kamera in Scheiben-mm, Hauptpunkt in der Bildmitte angenommen."""
    focal, _ = calibration._camera()
    width, height = calibration.size
    intrinsics = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]])
    columns = np.linalg.solve(intrinsics, calibration.board_to_image)
    columns /= np.linalg.norm(columns[:, 0])
    # Die Scheibe liegt vor der Kamera
    if columns[2, 2] < 0:
        columns = -columns
    x, y, translation = columns.T
    u, _, vt = np.linalg.svd(np.column_stack([x, y, np.cross(x, y)]))
    return -(u @ vt).T @ translation


def estimate_tilt(
    point: BoardPoint,
    lines: Sequence[tuple[np.ndarray, np.ndarray]],
) -> tuple[float, float] | None:
    """Neigung und Richtung aus je (Kameraposition, Richtung der Achse auf der Scheibe).

    Die Richtung zeigt von der Spitze zu den Flights. Die Achse mit Steigung s erscheint aus der
    Kamera C auf der Scheibe in Richtung s - (C_xy - Einstich) / C_z, mit 2 Kameras ist s bestimmt.
    """
    if len(lines) < 2:
        return None
    normals, offsets = [], []
    for camera, direction in lines:
        normal = np.array([-direction[1], direction[0]]) / np.linalg.norm(direction)
        normals.append(normal)
        offsets.append(normal @ ((camera[:2] - (point.x, point.y)) / camera[2]))
    normals, offsets = np.array(normals), np.array(offsets)
    if np.linalg.svd(normals, compute_uv=False)[-1] < MIN_SINE:
        return None
    slope = np.linalg.lstsq(normals, offsets, rcond=None)[0]
    tilt = float(np.degrees(np.arctan(np.linalg.norm(slope))))
    if np.median(np.abs(normals @ slope - offsets)) > MAX_FIT_ERROR or tilt > MAX_REAL_TILT:
        return None
    return tilt, float(np.degrees(np.arctan2(slope[0], slope[1])) % 360)


def _real_dart(
    folder: Path, dart: storage.SavedDart, calibrations: dict[str, Calibration]
) -> RealDart:
    lines = []
    if dart.before and dart.after:
        before, after, empty = (
            storage.load_images(folder, label) for label in (dart.before, dart.after, dart.empty)
        )
        axes = recognize(before, after, empty, calibrations, dart.changed).axes
        for name, axis in axes.items():
            tail, tip = calibrations[name].to_board(axis)
            direction = np.array([tail.x - tip.x, tail.y - tip.y])
            lines.append((camera_position(calibrations[name]), direction))
    tilt, lean = estimate_tilt(dart.point, lines) or (None, None)
    return RealDart(dart.point, tilt, lean)


def load_real(folders: Sequence[Path]) -> list[tuple[RealDart, ...]]:
    """Bestätigte Aufnahmen mit 3 Einstichen aus Ordnern wie `data/turns`."""
    turns = []
    for folder in folders:
        for meta in sorted(folder.glob("*/meta.json")):
            if meta.parent.suffix == ".tmp":
                continue
            verified, darts = storage.load_turn(meta.parent)
            darts = [d for d in darts if not d.removed and d.point]
            if not verified or len(darts) != DARTS:
                continue
            calibrations = {
                name: c for name, (_, c) in storage.load_calibrations(meta.parent).items()
            }
            turns.append(tuple(_real_dart(meta.parent, d, calibrations) for d in darts))
    return turns


def _wire_step(point: BoardPoint) -> int:
    return int(min(boundary_distance(point), WIRE_MM) // WIRE_STEP_MM)


def _jitter(rng: np.random.Generator, point: BoardPoint) -> BoardPoint:
    """Gestreut, aber im selben Feld und bei gleicher Stufe des Abstands zum Draht.

    Echte Darts stecken selten am Draht, freies Streuen würde das verwischen. Wer näher als
    WIRE_MIN_MM steckt, rückt in die erste erlaubte Stufe.
    """
    step = max(_wire_step(point), int(WIRE_MIN_MM // WIRE_STEP_MM))
    for _ in range(ATTEMPTS):
        x, y = rng.normal((point.x, point.y), POINT_JITTER_MM)
        moved = BoardPoint(float(x), float(y))
        if score_at(moved) == score_at(point) and _wire_step(moved) == step:
            return moved
    return point


def plan_real(real: RealTurns, spec: DartSpec, seed: int) -> PlannedThrow:
    """Eine echte Aufnahme, leicht gestreut. So bleiben Felder und Abstände erhalten."""
    rng = np.random.default_rng([seed, len(CASES)])
    pool = [(d.tilt, d.lean) for turn in real for d in turn if d.tilt is not None]
    if not pool:
        raise ValueError("Aus keiner echten Aufnahme ließ sich eine Neigung schätzen.")

    def draw(dart: RealDart, own: bool) -> Placement:
        tilt, lean = (dart.tilt, dart.lean)
        if not own or tilt is None:
            tilt, lean = pool[rng.integers(len(pool))]
        return Placement(
            _jitter(rng, dart.point),
            float(abs(rng.normal(tilt, TILT_JITTER))),
            float(rng.normal(lean, LEAN_JITTER) % 360),
            float(rng.uniform(0, 360)),
        )

    def build() -> PlannedThrow | None:
        placements: list[Placement] = []
        for dart in real[rng.integers(len(real))]:
            # Zuerst mit der eigenen Neigung, passt sie nicht, mit anderen echten
            for own in (True, False):
                candidate = _first_fitting(
                    partial(draw, dart, own),
                    # _jitter gibt ohne Fund den echten Punkt zurück, auch einen am Draht
                    lambda c: _off_wire(c.point) and _free(spec, c, placements),
                )
                if candidate:
                    break
            if candidate is None:
                return None
            placements.append(candidate)
        return PlannedThrow(None, tuple(placements))

    return _retry(build)
