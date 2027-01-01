import itertools
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from finn_gewinnt import storage
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.domain.board import BoardPoint, boundary_distance, polar, score_at
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.placement import Placement
from finn_gewinnt.vision.scene import Shot, recognize
from tools.synth import throws as planning
from tools.synth.model import REFERENCE_DART
from tools.synth.throws import (
    CASES,
    RealDart,
    camera_position,
    estimate_tilt,
    hidden_share,
    load_real,
    penetrates,
    plan_case,
    plan_real,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
# Wie die drei Kameras der echten Kalibrierung, auf 10 mm gerundet
CAMERAS = [np.array(c, float) for c in ((-10, 320, 240), (-290, -170, 250), (270, -130, 250))]
SEEDS = range(15)


def planned(case):
    return [plan_case(case, REFERENCE_DART, CAMERAS, seed) for seed in SEEDS]


def distance(a, b):
    return np.hypot(a.point.x - b.point.x, a.point.y - b.point.y)


def radius(placement):
    return np.hypot(placement.point.x, placement.point.y)


def axis_angle(a, b):
    return np.degrees(np.arccos(np.clip(a.rotation()[:, 2] @ b.rotation()[:, 2], -1, 1)))


def test_every_case_plans_three_darts_in_throw_order():
    assert len(CASES) == 6
    for case in CASES:
        throw = planned(case)[0]
        assert throw.case == case
        assert len(throw.placements) == 3
        assert (throw.push is not None) == (case == "angestoßen")


def test_close_darts_are_at_most_15_mm_from_an_earlier_one():
    for throw in planned("eng"):
        first, second, third = throw.placements
        assert distance(second, first) <= 15
        assert min(distance(third, first), distance(third, second)) <= 15


def test_last_dart_is_hidden_from_one_camera_by_the_stuck_ones():
    for throw in planned("verdeckt"):
        *stuck, last = throw.placements
        shares = [hidden_share(REFERENCE_DART, last, stuck, camera) for camera in CAMERAS]
        assert max(shares) >= 0.4


def test_edge_darts_are_from_the_double_ring_to_the_number_ring():
    radii = [radius(p) for throw in planned("rand") for p in throw.placements]

    assert min(radii) >= 159.6
    assert max(radii) <= 225.5
    # Auch außerhalb der Wertung
    assert max(radii) > 190


def test_wire_darts_are_next_to_a_wire_but_not_on_it():
    for throw in planned("draht"):
        for placement in throw.placements:
            assert 0.5 <= boundary_distance(placement.point) <= 2


@pytest.mark.parametrize("case", CASES)
def test_no_case_puts_a_dart_on_the_wire_itself(case):
    for seed in range(60):
        throw = plan_case(case, REFERENCE_DART, CAMERAS, seed)
        for placement in (*throw.placements, *throw.poses(3)):
            assert boundary_distance(placement.point) >= 0.5


def test_real_like_throws_move_darts_off_the_wire_but_keep_the_field():
    # 0,1 mm außen am Triple-Ring von 20, 6 und 3
    real = [tuple(RealDart(polar(107.1, degrees), 25, 30) for degrees in (0, 90, 180))]

    for seed in SEEDS:
        for placement, dart in zip(
            plan_real(real, REFERENCE_DART, seed).placements, real[0], strict=True
        ):
            assert 0.5 <= boundary_distance(placement.point) < 1
            assert score_at(placement.point) == score_at(dart.point)


def test_a_real_dart_on_the_wire_that_cannot_be_moved_is_not_used(monkeypatch):
    # Ohne Streuung bleibt der echte Punkt, hier 0,1 mm vom Draht
    monkeypatch.setattr(planning, "POINT_JITTER_MM", 0.0)
    real = [
        tuple(RealDart(polar(radius, degrees), 25, 30) for degrees in (0, 90, 180))
        for radius in (107.1, 120.0)
    ]

    for seed in SEEDS:
        for placement in plan_real(real, REFERENCE_DART, seed).placements:
            assert boundary_distance(placement.point) >= 0.5


def test_steep_darts_are_tilted_more_than_usual_in_every_direction():
    placements = [p for throw in planned("geneigt") for p in throw.placements]

    assert all(35 <= p.tilt <= 50 for p in placements)
    assert len({int(p.lean // 90) for p in placements}) == 4


def test_pushed_dart_turns_around_its_tip_when_a_later_one_hits():
    for throw in planned("angestoßen"):
        push = throw.push
        before = throw.placements[push.dart]
        assert push.dart < push.by
        assert push.after.point == before.point
        assert 3 <= axis_angle(before, push.after) <= 12
        assert distance(before, throw.placements[push.by]) <= 20
        assert throw.poses(push.by)[push.dart] == before
        assert throw.poses(push.by + 1)[push.dart] == push.after
        assert throw.poses(3)[push.dart] == push.after
        assert len(throw.poses(1)) == 1


@pytest.mark.parametrize(
    "case, expected",
    [
        ("eng", (False, True, True)),
        ("verdeckt", (False, False, True)),
        ("rand", (True, True, True)),
        ("draht", (True, True, True)),
        ("geneigt", (True, True, True)),
    ],
)
def test_darts_that_make_up_the_case_are_marked(case, expected):
    assert planned(case)[0].makes_case() == expected


def test_only_the_pushing_dart_makes_up_a_push():
    throws = planned("angestoßen")

    assert {throw.push.by for throw in throws} == {1, 2}
    for throw in throws:
        assert throw.makes_case() == tuple(n == throw.push.by for n in range(3))


def test_no_dart_of_a_real_like_throw_makes_up_a_case():
    assert plan_real(REAL, REFERENCE_DART, 1).makes_case() == (False, False, False)


def barrel_gap(a, b):
    """Kleinster Abstand der Barrel-Achsen, unabhängig vom Modul gerechnet."""
    z = np.linspace(20, 53, 200)
    points = [p.to_board(np.outer(z, (0, 0, 1))) for p in (a, b)]
    return np.linalg.norm(points[0][:, None] - points[1][None], axis=2).min()


def test_no_dart_is_stuck_inside_another():
    real = [tuple(RealDart(BoardPoint(x, 100), 25, 30) for x in (0, 5, 10))]
    throws = [t for case in CASES for t in planned(case)]
    throws += [plan_real(real, REFERENCE_DART, seed) for seed in SEEDS]

    for throw in throws:
        for count in (2, 3):
            for a, b in itertools.combinations(throw.poses(count), 2):
                assert barrel_gap(a, b) >= 6.7
                assert not penetrates(REFERENCE_DART, a, b)


def at(x, y=0, tilt=0, lean=0, spin=0):
    return Placement(BoardPoint(x, y), tilt, lean, spin)


def test_solid_parts_must_not_touch_but_flights_may_cross():
    assert penetrates(REFERENCE_DART, at(0), at(5, spin=45))
    assert not penetrates(REFERENCE_DART, at(0), at(100))
    # Der Schaft des zweiten liegt in der Ebene eines Flügels des ersten
    assert penetrates(REFERENCE_DART, at(0), at(8))
    # Zwischen zwei Flügeln: nur die Flights überschneiden sich
    assert not penetrates(REFERENCE_DART, at(0, spin=45), at(8, spin=45))


def test_crossing_shafts_penetrate_although_the_tips_are_apart():
    assert penetrates(REFERENCE_DART, at(0, tilt=20, lean=90), at(20, tilt=20, lean=270))


def test_dart_is_hidden_only_from_the_side_of_the_stuck_one():
    stuck, dart = [at(0, 12)], at(0, 0)
    above, below = np.array((0, 320, 240.0)), np.array((0, -320, 240.0))

    assert hidden_share(REFERENCE_DART, dart, stuck, above) > 0.5
    assert hidden_share(REFERENCE_DART, dart, stuck, below) == 0
    assert hidden_share(REFERENCE_DART, dart, [], above) == 0


def test_flights_hide_what_the_barrel_does_not():
    # Sichtstrahl weit über dem Barrel des steckenden, durch seine Flights
    stuck, camera = [at(0, 30)], np.array((0, 320, 240.0))

    assert hidden_share(REFERENCE_DART, at(14), stuck, camera) > 0


def test_same_seed_gives_same_throws_in_another_process():
    code = (
        "from tools.synth.throws import CASES, plan_case\n"
        "from tools.synth.model import REFERENCE_DART\n"
        f"cameras = {[c.tolist() for c in CAMERAS]}\n"
        "print([plan_case(c, REFERENCE_DART, cameras, 3) for c in CASES])"
    )
    here = str([plan_case(c, REFERENCE_DART, [c.tolist() for c in CAMERAS], 3) for c in CASES])
    for hash_seed in ("1", "2"):
        other = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT,
            env={**os.environ, "PYTHONHASHSEED": hash_seed, "PYTHONUTF8": "1"},
            capture_output=True,
            encoding="utf-8",
            check=True,
        )
        assert other.stdout.strip() == here


def test_other_seed_gives_other_throws():
    for case in CASES:
        assert len({throw.placements for throw in planned(case)}) == len(SEEDS)


REAL = [
    (
        RealDart(BoardPoint(0, 103), 20, 10),
        RealDart(BoardPoint(10, 101), 30, 40),
        RealDart(BoardPoint(-80, -40), None, None),
    ),
    (
        RealDart(BoardPoint(50, 50), 25, 20),
        RealDart(BoardPoint(-50, 50), 25, 20),
        RealDart(BoardPoint(0, -120.5), 25, 20),
    ),
]


def test_real_like_throws_stay_close_to_a_real_one():
    seen = set()
    for seed in range(40):
        throw = plan_real(REAL, REFERENCE_DART, seed)
        source = min(REAL, key=lambda turn: distance(turn[0], throw.placements[0]))
        seen.add(REAL.index(source))
        assert throw.case is None and throw.push is None
        for placement, real in zip(throw.placements, source, strict=True):
            assert distance(placement, real) < 10
            assert score_at(placement.point) == score_at(real.point)
            assert (boundary_distance(placement.point) <= 2) == (boundary_distance(real.point) <= 2)
            # Ohne eigene Schätzung eine andere echte Neigung
            assert 10 <= placement.tilt <= 40
            if real.tilt is not None:
                assert abs(placement.tilt - real.tilt) < 8
    assert seen == {0, 1}
    assert plan_real(REAL, REFERENCE_DART, 1) == plan_real(REAL, REFERENCE_DART, 1)
    assert plan_real(REAL, REFERENCE_DART, 1) != plan_real(REAL, REFERENCE_DART, 2)


def test_real_like_throws_keep_the_distance_to_the_wire():
    # Außen am Triple-Ring von 20, 6 und 3, je 0,7 bis 1,8 mm vom Draht
    # Die Neigung verrät, aus welcher Aufnahme gestreut wurde
    real = [
        tuple(RealDart(polar(107 + d, degrees), tilt, 30) for degrees in (0, 90, 180))
        for d, tilt in ((0.7, 10), (1.2, 30), (1.8, 50))
    ]

    def step(point):
        return int(boundary_distance(point) // 0.5)

    moved = 0
    for seed in range(100):
        throw = plan_real(real, REFERENCE_DART, seed)
        source = min(real, key=lambda turn: abs(turn[0].tilt - throw.placements[0].tilt))
        for placement, dart in zip(throw.placements, source, strict=True):
            assert step(placement.point) == step(dart.point)
            moved += distance(placement, dart) > 0.1
    # Gestreut wird trotzdem, etwa entlang des Drahts
    assert moved > 250


def pinhole(position):
    """Kalibrierung einer Kamera an `position`, die auf die Scheibenmitte blickt."""
    forward = -position / np.linalg.norm(position)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    rotation = np.array([right, np.cross(forward, right), forward])
    intrinsics = np.array([[750, 0, 640], [0, 750, 360], [0, 0, 1]])
    matrix = intrinsics @ np.column_stack([rotation[:, 0], rotation[:, 1], -rotation @ position])
    return Calibration(matrix / matrix[2, 2], (1280, 720))


@pytest.mark.parametrize("position", CAMERAS)
def test_camera_position_is_found_from_the_calibration(position):
    assert camera_position(pinhole(position)) == pytest.approx(position, abs=1e-3)


@pytest.mark.parametrize("tilt, lean", [(0, 0), (25, 30), (40, 200), (15, 290)])
def test_tilt_is_estimated_from_the_axis_on_the_board(tilt, lean):
    placement = Placement(BoardPoint(40, -60), tilt, lean, 0)
    points = placement.to_board(np.array([(0, 0, 0), (0, 0, 80.0)]))
    lines = []
    for camera in CAMERAS:
        # Schatten der Achse aus Sicht der Kamera auf der Scheibe
        tip, end = (camera + (p - camera) * camera[2] / (camera[2] - p[2]) for p in points)
        lines.append((camera, (end - tip)[:2]))

    found_tilt, found_lean = estimate_tilt(placement.point, lines)

    assert found_tilt == pytest.approx(tilt, abs=1e-6)
    if tilt:
        assert found_lean == pytest.approx(lean, abs=1e-6)


def test_tilt_needs_two_different_views():
    line = (CAMERAS[0], np.array((0, 1.0)))

    assert estimate_tilt(BoardPoint(0, 0), [line]) is None
    assert estimate_tilt(BoardPoint(0, 0), [line, line]) is None


def images(number, label):
    folder = FIXTURES / f"dart-{number:02}"
    return {f.camera: f.image for f in ReplaySource(folder, label).read().frames}


def save_recorded_turn(folder, count=3, verified=True):
    """Die erste echte Aufnahme aus den Testbildern, als wäre sie bestätigt."""
    loaded = storage.load_calibrations(FIXTURES / "dart-01")
    ids = {name: unique_id for name, (unique_id, _) in loaded.items()}
    calibrations = {name: calibration for name, (_, calibration) in loaded.items()}
    empty = images(1, "before")
    darts = []
    for number in range(1, count + 1):
        before, after = images(number, "before"), images(number, "after")
        hit = recognize(before, after, empty, calibrations, tuple(before)).hit
        dart = Dart(point=hit.point, cameras=hit.cameras)
        darts.append((dart, Shot(before, after, empty, tuple(before)), False))
    storage.save_turn(folder, darts, ids, calibrations, verified)
    return [dart.point for dart, _, _ in darts]


def test_real_turns_are_loaded_with_tilt_from_the_axes(tmp_path):
    points = save_recorded_turn(tmp_path / "turn-1")
    save_recorded_turn(tmp_path / "turn-2", count=2)
    save_recorded_turn(tmp_path / "turn-3", verified=False)

    (turn,) = load_real([tmp_path])

    assert [dart.point for dart in turn] == points
    # Nicht jede Achse passt, der Rest liefert Neigung und Richtung
    estimated = [dart for dart in turn if dart.tilt is not None]
    assert len(estimated) >= 2
    for dart in estimated:
        assert 0 < dart.tilt < 45
        # Wie bei den meisten echten Würfen zeigen die Flights eher zur 20
        assert dart.lean < 90 or dart.lean > 300
