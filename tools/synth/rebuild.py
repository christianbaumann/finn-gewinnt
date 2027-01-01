"""Echte Aufnahmen nachbauen und beide gleich auswerten, das Rendern braucht die Gruppe `synth`.

Je Dart wird die Lage an die Bilder angepasst: Der Umriss des Referenzdarts soll die Änderung
zwischen Vorher- und Nachher-Bild decken.

Einstich ist die bestätigte Position. Wo niemand korrigiert hat, ist das der Punkt, den die
Erkennung beim Werfen fand, unabhängig von ihr sind dort nur Neigung und Drehung. Bei
korrigierten Würfen ist die Position ein Klick ins richtige Feld, dort wird der Einstich im
ganzen Feld angepasst.

```sh
uv run --group synth python -m tools.synth.rebuild data/turns data/turns-check --out <Ordner>
```
"""

import argparse
import json
import math
import sys
import zlib
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import cache, cached_property, partial
from itertools import product
from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.accuracy import Evaluation, Throw, evaluate
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.domain.board import BoardPoint, score_at
from finn_gewinnt.vision.camera import Camera, camera_from
from finn_gewinnt.vision.dart_axis import change_mask
from finn_gewinnt.vision.placement import Placement
from tools.synth.compose import Images, photo_area, render_throw
from tools.synth.dart_mesh import build_parts
from tools.synth.model import REFERENCE_DART, DartSpec

# Suche der Lage: erst grob über alle Werte, dann mit halbierten Schritten um die besten. Die
# Deckung ist zerklüftet, ein gröberes Raster blieb bei echten Würfen in Nebenmaxima hängen.
TILTS = (3.0, 8.0, 13.0, 18.0, 23.0, 28.0, 33.0, 38.0, 43.0, 50.0, 58.0, 66.0, 74.0)
LEANS = tuple(range(0, 360, 15))
SPINS = (0.0, 22.5, 45.0, 67.5)
MAX_TILT = 85.0
STEPS = (4.0, 10.0, 12.0)  # Neigung, Richtung, Drehung in Grad
ROUNDS = 5
STARTS = 12  # so viele Beste der groben Suche werden verfeinert, alle verschieden
START_APART_DEGREES = (8.0, 15.0)  # Achse oder Drehung weichen so weit ab
# Freier Einstich: Raster über das ganze Feld, der Klick sagt nichts über die Stelle darin
POINT_STEP_MM = 7.0
POINT_STARTS = 8
BOARD_LIMIT_MM = 215.0  # weiter außen steckt kein Dart
PIVOT_MM = 120.0  # Höhe entlang der Achse, etwa bei den Flights
# Ein steckender Dart gilt als angestoßen: so viele geänderte Pixel an ihm und neue Lage so viel
# besser
BUMP_PIXELS = 120
BUMP_GAIN = 0.03
# Rechenfäden eines Laufs über alle Prozesse, am Rechner wird nebenher gearbeitet
THREADS = 12
# Mit nur einem Faden bleibt das Rendern von Mitsuba hängen
MIN_THREADS = 2


@cache
def _outlines(spec: DartSpec) -> tuple[np.ndarray, list[tuple[slice, bool]]]:
    """Alle Eckpunkte im Körper, dazu je Teil sein Bereich darin und ob sein Umriss die konvexe
    Hülle ist.
    """
    points, parts, end = [], [], 0
    for part in build_parts(spec):
        vertices, is_round = part.vertices, part.material != "flight"
        if not is_round:
            # Außen hin, auf der Achse zurück
            outer, inner = np.split(vertices, 2)
            vertices = np.vstack([outer, inner[::-1]])
        points.append(vertices)
        parts.append((slice(end, end + len(vertices)), is_round))
        end += len(vertices)
    return np.vstack(points), parts


def _polygons(camera: Camera, spec: DartSpec, board_points: np.ndarray) -> list[np.ndarray]:
    """Umriss je Teil im Bild, mit 4 Nachkommabits für `fillPoly`."""
    pixels = camera.project(board_points).astype(np.float32)
    polygons = []
    for part, is_round in _outlines(spec)[1]:
        outline = cv2.convexHull(pixels[part])[:, 0] if is_round else pixels[part]
        polygons.append(np.round(outline * 16).astype(np.int32))
    return polygons


def _fill(mask: np.ndarray, polygons: list[np.ndarray]) -> None:
    for polygon in polygons:
        cv2.fillPoly(mask, [polygon], 1, cv2.LINE_8, 4)


def silhouette(camera: Camera, spec: DartSpec, placement: Placement) -> np.ndarray:
    """1, wo der Dart im Bild der Kamera liegt."""
    width, height = camera.size
    mask = np.zeros((height, width), np.uint8)
    _fill(mask, _polygons(camera, spec, placement.to_board(_outlines(spec)[0])))
    return mask


@dataclass(frozen=True)
class View:
    """Änderung im Bild einer Kamera, `hidden` sind Pixel, die nichts aussagen."""

    camera: Camera
    changed: np.ndarray
    hidden: np.ndarray

    @cached_property
    def changed_count(self) -> int:
        return cv2.countNonZero(self.changed)


def _views(
    cameras: dict[str, Camera],
    before: Images,
    after: Images,
    others: Sequence[Placement],
    spec: DartSpec,
) -> list[View]:
    """Wo andere Darts stecken, ist der gesuchte vor ihnen nicht vom Vorher-Bild zu trennen."""
    views = []
    for name, camera in cameras.items():
        # Außerhalb des Zuschnitts ist auch der echte Dart nicht zu sehen
        hidden = np.ones(camera.size[::-1], np.uint8)
        hidden[photo_area(before[name])] = 0
        for other in others:
            hidden |= silhouette(camera, spec, other)
        changed = change_mask(before[name], after[name]) & (1 - hidden)
        views.append(View(camera, changed, hidden))
    return views


def overlap(views: Sequence[View], spec: DartSpec, placement: Placement) -> float:
    """Schnitt durch Vereinigung von Umriss und Änderung über alle Kameras, 0 bis 1."""
    board_points = placement.to_board(_outlines(spec)[0])
    both = either = 0
    for view in views:
        polygons = _polygons(view.camera, spec, board_points)
        # Nur im Rechteck um den Umriss zeichnen und zählen, das ist um ein Vielfaches schneller
        corners = np.vstack(polygons)
        x0, y0 = np.clip(corners.min(axis=0) // 16 - 1, 0, view.camera.size)
        x1, y1 = np.clip(corners.max(axis=0) // 16 + 3, 0, view.camera.size)
        common = area = 0
        if x1 > x0 and y1 > y0:
            shape = np.zeros((y1 - y0, x1 - x0), np.uint8)
            _fill(shape, [p - (x0 * 16, y0 * 16) for p in polygons])
            shape &= 1 - view.hidden[y0:y1, x0:x1]
            common = cv2.countNonZero(shape & view.changed[y0:y1, x0:x1])
            area = cv2.countNonZero(shape)
        both += common
        either += area + view.changed_count - common
    return both / max(either, 1)


def _clamped(placement: Placement) -> Placement:
    return replace(
        placement,
        tilt=float(np.clip(placement.tilt, 0.0, MAX_TILT)),
        lean=placement.lean % 360,
        spin=placement.spin % 90,
    )


def _pivoted(placement: Placement, point: BoardPoint) -> Placement:
    """Neuer Einstich, das hintere Ende bleibt, wo es ist."""
    end = placement.to_board(np.array([(0.0, 0.0, PIVOT_MM)]))[0]
    x, y, z = end - (point.x, point.y, 0.0)
    return replace(
        placement,
        point=point,
        tilt=float(np.degrees(np.arctan2(np.hypot(x, y), z))),
        lean=float(np.degrees(np.arctan2(x, y))),
    )


def refine(
    views: Sequence[View], spec: DartSpec, start: Placement, field: str | None = None
) -> tuple[float, Placement]:
    """Verbessert die Lage schrittweise. Mit `field` darf sich auch der Einstich darin bewegen."""
    best, placement = overlap(views, spec, start), start
    steps, shift = np.array(STEPS), POINT_STEP_MM / 2
    for _ in range(ROUNDS):
        improved = True
        while improved:
            improved = False
            moves = [
                replace(placement, tilt=placement.tilt + steps[0]),
                replace(placement, tilt=placement.tilt - steps[0]),
                replace(placement, lean=placement.lean + steps[1]),
                replace(placement, lean=placement.lean - steps[1]),
                replace(placement, spin=placement.spin + steps[2]),
                replace(placement, spin=placement.spin - steps[2]),
            ]
            moves += [
                replace(
                    placement,
                    tilt=placement.tilt + i * steps[0],
                    lean=placement.lean + j * steps[1],
                )
                for i, j in product((-1, 1), repeat=2)
            ]
            if field:
                # Einstich verschieben: mit dem ganzen Dart oder bei stehenden Flights
                p = placement.point
                for dx, dy in product((-shift, 0.0, shift), repeat=2):
                    point = BoardPoint(p.x + dx, p.y + dy)
                    if (dx or dy) and score_at(point).label == field:
                        moves.append(replace(placement, point=point))
                        moves.append(_pivoted(placement, point))
            for move in map(_clamped, moves):
                value = overlap(views, spec, move)
                if value > best:
                    best, placement, improved = value, move, True
        steps, shift = steps / 2, shift / 2
    return best, placement


def _field_points(click: BoardPoint, field: str) -> list[BoardPoint]:
    reach = np.arange(-BOARD_LIMIT_MM, BOARD_LIMIT_MM + 1, POINT_STEP_MM)
    points = [BoardPoint(float(x), float(y)) for x, y in product(reach, reach)]
    return [click] + [
        p for p in points if score_at(p).label == field and math.hypot(p.x, p.y) <= BOARD_LIMIT_MM
    ]


def _apart(chosen: Sequence[Placement], candidate: Placement) -> bool:
    axis, spin = START_APART_DEGREES
    return all(
        c.point != candidate.point
        or _angle(c, candidate) >= axis
        or abs((c.spin - candidate.spin + 45) % 90 - 45) >= spin
        for c in chosen
    )


def fit(
    views: Sequence[View], spec: DartSpec, point: BoardPoint, field: str | None = None
) -> tuple[float, Placement]:
    """Lage, deren Umriss die Änderung am besten deckt, und die Deckung."""

    def ranked(candidates: list[Placement]) -> list[Placement]:
        return sorted(candidates, key=lambda c: overlap(views, spec, c), reverse=True)

    points = [point]
    if field:
        # Erst den Einstich grob mit wenigen Lagen, sonst ist die Suche zu groß
        rough = [
            Placement(p, tilt, lean, 0.0)
            for p in _field_points(point, field)
            for tilt, lean in product((8.0, 28.0, 48.0), range(0, 360, 45))
        ]
        points = []
        for candidate in ranked(rough):
            if candidate.point not in points:
                points.append(candidate.point)
            if len(points) == POINT_STARTS:
                break
    starts: list[Placement] = []
    for candidate in ranked(
        [Placement(p, t, lean, s) for p, t, lean, s in product(points, TILTS, LEANS, SPINS)]
    ):
        if _apart(starts, candidate):
            starts.append(candidate)
        if len(starts) == STARTS:
            break
    return max((refine(views, spec, s, field) for s in starts), key=lambda r: r[0])


def _angle(first: Placement, second: Placement) -> float:
    cosine = first.rotation()[:, 2] @ second.rotation()[:, 2]
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


def _bumped(
    cameras: dict[str, Camera],
    images: tuple[Images, Images, Images],
    placements: list[Placement],
    number: int,
    spec: DartSpec,
) -> Placement | None:
    """Neue Lage des steckenden Darts `number`, falls der zuletzt geworfene ihn angestoßen hat."""
    empty, before, after = images
    old, new = placements[number], placements[-1]
    disturbed = 0
    for name, camera in cameras.items():
        near = cv2.dilate(silhouette(camera, spec, old), np.ones((9, 9), np.uint8))
        thrown = cv2.dilate(silhouette(camera, spec, new), np.ones((15, 15), np.uint8))
        disturbed += cv2.countNonZero(change_mask(before[name], after[name]) & near & (1 - thrown))
    if disturbed < BUMP_PIXELS:
        return None
    others = [p for i, p in enumerate(placements) if i != number]
    views = _views(cameras, empty, after, others, spec)
    value, moved = refine(views, spec, old)
    if value - overlap(views, spec, old) < BUMP_GAIN:
        return None
    return moved


def _is_corrected(entry: dict) -> bool:
    """Bestätigt ist dann ein Klick und nicht der erkannte Einstich."""
    found = entry["recognized"]
    return not found or found["position"] != entry["confirmed"]["position"]


def rebuild_turn(folder: Path, out: Path, spec: DartSpec = REFERENCE_DART) -> list[dict] | None:
    """Schreibt die nachgebaute Aufnahme nach `out`, je Dart die angepasste Lage als Ergebnis.

    Leere Scheibe ist das Vorher-Bild des ersten Darts. Unbestätigte Aufnahmen entfallen (None),
    gelöschte Treffer und Abpraller bekommen keine Bilder.
    """
    meta = json.loads((folder / storage.META_FILE).read_text(encoding="utf-8"))
    if not meta["verified"]:
        return None
    _, darts = storage.load_turn(folder)
    saved = storage.load_calibrations(folder)
    calibrations = {name: c for name, (_, c) in saved.items()}
    ids = {name: unique_id for name, (unique_id, _) in saved.items()}
    cameras = {name: camera_from(c) for name, c in calibrations.items()}
    target = out / folder.name
    seed = zlib.crc32(folder.name.encode())

    def write(images: Images, label: str) -> None:
        frames = FrameSet(tuple(Frame(name, image, 0.0) for name, image in images.items()))
        storage.save_frames(frames, target, label, ids, calibrations, crop=False)

    empty = rendered = base = None
    placements: list[Placement] = []
    fits = []
    for number, (entry, dart) in enumerate(zip(meta["darts"], darts, strict=True)):
        if dart.removed or not dart.before or not dart.point:
            continue
        if base is None:
            base = storage.load_images(folder, dart.empty)
            empty = rendered = render_throw(base, calibrations, [], seed=seed)
        before, after = (storage.load_images(folder, x) for x in (dart.before, dart.after))
        field = dart.field if _is_corrected(entry) else None
        views = _views(cameras, before, after, placements, spec)
        value, placement = fit(views, spec, dart.point, field)
        placements.append(placement)
        stuck_before = placements[:-1]
        bumped = []
        for other in range(len(stuck_before)):
            moved = _bumped(cameras, (base, before, after), placements, other, spec)
            if moved:
                placements[other] = moved
                bumped.append(other)
        if bumped:
            # Die Bewegung der angestoßenen gehört nicht zum neuen Dart: alte und neue Lage
            # ausblenden und ihn neu anpassen
            moved_darts = [placements[i] for i in bumped]
            views = _views(cameras, before, after, stuck_before + moved_darts, spec)
            value, placements[-1] = fit(views, spec, dart.point, field)
            placement = placements[-1]
        write(rendered, dart.before)
        stuck = [(spec, p) for p in placements]
        rendered = render_throw(base, calibrations, stuck, seed=seed + number + 1)
        write(rendered, dart.after)
        if dart.empty != dart.before:
            write(empty, dart.empty)
        fits.append(
            {
                "dart": number + 1,
                "overlap": value,
                "point": [placement.point.x, placement.point.y],
                "tilt": placement.tilt,
                "lean": placement.lean,
                "spin": placement.spin,
                "corrected": field is not None,
                "bumped": [i + 1 for i in bumped],
            }
        )
    target.mkdir(parents=True, exist_ok=True)
    path = target / storage.META_FILE
    written = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    written |= {"verified": True, "darts": meta["darts"], "rebuild": fits}
    path.write_text(json.dumps(written, indent=2), encoding="utf-8")
    return fits


def _share(part: int, total: int) -> str:
    return f"{part}/{total} = {part / total:.1%}"


def compare(real: Evaluation, rebuilt: Evaluation) -> str:
    """Anteile beider Läufe und je Wurf, ob dieselben scheitern."""
    first = {t.name: t for t in real.throws}
    second = {t.name: t for t in rebuilt.throws}
    if first.keys() != second.keys():
        raise ValueError("Echt und nachgebaut enthalten nicht dieselben Würfe.")
    total = len(first)

    def line(title: str, holds) -> str:
        real_count = sum(map(holds, first.values()))
        synth_count = sum(map(holds, second.values()))
        points = (synth_count - real_count) / total * 100
        return (
            f"{title}: echt {_share(real_count, total)}, nachgebaut"
            f" {_share(synth_count, total)}, Abweichung {points:+.1f} Punkte"
        )

    def table(title: str, holds) -> list[str]:
        counts = {(a, b): 0 for a in (True, False) for b in (True, False)}
        for name, throw in first.items():
            counts[holds(throw), holds(second[name])] += 1
        return [
            f"\n{title} (echt / nachgebaut)",
            f"  beide ja {counts[True, True]}, nur echt {counts[True, False]},"
            f" nur nachgebaut {counts[False, True]}, keiner {counts[False, False]}",
        ]

    def full(throw: Throw) -> bool:
        return throw.cameras == 3

    def right(throw: Throw) -> bool:
        return throw.correct

    lines = [line("3 Kameras mit Dartachse", full), line("Quote", right)]
    lines += table("Richtig erkannt", right) + table("3 Kameras mit Dartachse", full)
    lines.append("\nFalsch in mindestens einem Lauf (Soll: echt / nachgebaut)")
    lines += [
        f"  {name}: {throw.expected}: {throw.found or '-'} / {second[name].found or '-'}"
        for name, throw in first.items()
        if not (throw.correct and second[name].correct)
    ]
    return "\n".join(lines)


def combined(folders: Sequence[Path]) -> Evaluation:
    """`evaluate` über mehrere Ordner."""
    parts = [evaluate(folder) for folder in folders]
    return Evaluation(
        tuple(t for part in parts for t in part.throws),
        sum(p.bounces for p in parts),
        sum(p.removed for p in parts),
        sum(p.unverified for p in parts),
    )


def _limit_threads(count: int) -> None:
    """Sonst startet jeder Prozess so viele Fäden, wie der Rechner Kerne hat."""
    import drjit as dr

    dr.set_thread_count(count)
    cv2.setNumThreads(0)  # nur 0 wirkt unter macOS und heißt ohne eigene Fäden


def pool_options(jobs: int) -> dict:
    """Für `ProcessPoolExecutor`: alle `jobs` Prozesse zusammen halten sich an `THREADS`."""
    return {"initializer": _limit_threads, "initargs": (max(MIN_THREADS, THREADS // jobs),)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("turns", nargs="+", type=Path, help="Ordner wie data/turns")
    parser.add_argument("--out", required=True, type=Path, help="Ordner für die Nachbauten")
    parser.add_argument("--jobs", type=int, default=6, help="parallele Prozesse")
    args = parser.parse_args(argv)
    for folder in args.turns:
        out = args.out / folder.name
        turns = sorted(m.parent for m in folder.glob("*/meta.json") if m.parent.suffix != ".tmp")
        with ProcessPoolExecutor(args.jobs, **pool_options(args.jobs)) as pool:
            for turn, fits in zip(
                turns, pool.map(partial(rebuild_turn, out=out), turns), strict=True
            ):
                if fits is not None:
                    values = " ".join(f"{f['overlap']:.2f}" for f in fits)
                    print(f"{turn.name}: Deckung {values}", flush=True)
    rebuilt = combined([args.out / folder.name for folder in args.turns])
    print(compare(combined(args.turns), rebuilt))
    return 0


if __name__ == "__main__":
    sys.exit(main())
