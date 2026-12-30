import json
from dataclasses import asdict, replace

import numpy as np
import pytest

from finn_gewinnt.domain.board import BoardPoint
from tools.synth.dart_mesh import FLIGHT_OUTLINES, SEGMENTS, build_parts, mitsuba_shapes
from tools.synth.model import (
    FLIGHT_PATTERNS,
    FLIGHT_SHAPES,
    REFERENCE_DART,
    Placement,
)

OTHER = replace(
    REFERENCE_DART,
    barrel_length=40,
    barrel_diameter=8.0,
    barrel_color="#c9a54a",
    shaft_length=30,
    shaft_color="#c8202a",
    flight_length=36,
    flight_width=30,
    flight_shape="kite",
    flight_pattern="plain",
    flight_color="#f2f2f2",
)


OTHER_PLAIN = replace(OTHER, barrel_accent_color=None)


def vertices(spec, prefix):
    return np.concatenate([p.vertices for p in build_parts(spec) if p.name.startswith(prefix)])


def radius(points):
    return np.hypot(points[:, 0], points[:, 1]).max()


@pytest.mark.parametrize("spec", [REFERENCE_DART, OTHER])
def test_body_matches_spec(spec):
    body = vertices(spec, "")

    assert body[:, 2].min() == 0
    assert body[:, 2].max() == pytest.approx(spec.length)
    assert 2 * radius(vertices(spec, "barrel")) == pytest.approx(spec.barrel_diameter)
    assert 2 * radius(vertices(spec, "flight")) == pytest.approx(spec.flight_width)
    assert np.ptp(vertices(spec, "flight")[:, 0]) == pytest.approx(spec.flight_width)


def test_four_flights_and_colors_of_the_spec():
    parts = {p.name: p for p in build_parts(OTHER)}

    assert sum(name.startswith("flight") for name in parts) == 4
    assert parts["shaft"].color == OTHER.shaft_color
    assert parts["barrel_0"].color == OTHER.barrel_color
    assert parts["flight_0"].color == OTHER.flight_color
    assert parts["flight_0"].texture is None


@pytest.mark.parametrize("spec", [REFERENCE_DART, replace(OTHER, tip_length=20, barrel_length=52)])
def test_tip_barrel_and_shaft_join_at_the_spec_lengths(spec):
    tip, barrel, shaft = (vertices(spec, name)[:, 2] for name in ("tip", "barrel", "shaft"))
    barrel_end = spec.tip_length + spec.barrel_length

    assert (tip.min(), tip.max()) == pytest.approx((0, spec.tip_length))
    assert (barrel.min(), barrel.max()) == pytest.approx((spec.tip_length, barrel_end))
    assert shaft.min() == pytest.approx(barrel_end)


def test_barrel_grooves_take_the_ring_color():
    parts = [p for p in build_parts(REFERENCE_DART) if p.name.startswith("barrel")]
    grooves = [p for p in parts if p.color == REFERENCE_DART.barrel_ring_color]

    assert len(grooves) == REFERENCE_DART.barrel_rings
    assert all(radius(p.vertices[SEGMENTS:-SEGMENTS]) < radius(p.vertices) for p in grooves)


def test_every_shape_and_pattern_builds():
    assert set(FLIGHT_OUTLINES) == set(FLIGHT_SHAPES)
    for shape in FLIGHT_SHAPES:
        for pattern in FLIGHT_PATTERNS:
            build_parts(replace(REFERENCE_DART, flight_shape=shape, flight_pattern=pattern))


def test_unknown_pattern_is_rejected():
    with pytest.raises(ValueError):
        build_parts(replace(REFERENCE_DART, flight_pattern="?"))


def rgb(color):
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)])


def fin(spec):
    return next(p for p in build_parts(spec) if p.name == "flight_0")


def test_marbled_flights_show_veins_on_dark_ground():
    texture = fin(REFERENCE_DART).texture.astype(float)
    base, pattern = rgb(REFERENCE_DART.flight_color), rgb(REFERENCE_DART.flight_pattern_color)
    brightness = ((texture - base) / (pattern - base)).mean(axis=-1)

    # Grund glänzt stellenweise und bleibt dunkel, Adern sind unterschiedlich hell
    assert len(np.unique(texture.reshape(-1, 3), axis=0)) > 30
    assert (texture <= pattern).all()
    assert 0.5 < (brightness < 0.2).mean() < 0.85
    assert np.ptp(brightness[brightness >= 0.2]) > 0.6


def test_marbled_film_lets_light_through_between_the_veins():
    part = fin(REFERENCE_DART)

    assert set(np.unique(part.opacity)) == {np.float32(0.98), np.float32(1.0)}
    assert 0.5 < (part.opacity < 1).mean() < 0.85
    assert fin(OTHER).opacity is None


def test_barrel_accent_ring_and_lighter_sleeve():
    parts = {p.name: p for p in build_parts(REFERENCE_DART)}
    accent, ring = REFERENCE_DART.barrel_accent_color, REFERENCE_DART.barrel_ring_color
    grooves = [p for p in parts.values() if p.color == ring]

    assert parts["barrel_ring"].color == parts["barrel_line"].color == accent
    # Ringe hinter den Rillen, der Abschnitt dazwischen heller als der Barrel
    assert parts["barrel_ring"].vertices[:, 2].min() > max(g.vertices[:, 2].max() for g in grooves)
    assert (rgb(parts["barrel_sleeve"].color) > rgb(REFERENCE_DART.barrel_color) + 30).all()
    assert not {"barrel_ring", "barrel_sleeve"} & {p.name for p in build_parts(OTHER_PLAIN)}


def test_spec_survives_json():
    stored = json.loads(json.dumps(asdict(OTHER)))

    assert type(OTHER)(**stored) == OTHER


def place(tilt=0.0, lean=0.0, spin=0.0):
    return Placement(BoardPoint(10, -20), tilt, lean, spin)


@pytest.mark.parametrize(
    "lean, direction", [(0, (0, 0.5, 0.866)), (90, (0.5, 0, 0.866)), (180, (0, -0.5, 0.866))]
)
def test_dart_leans_clockwise_from_the_20(lean, direction):
    start, end = place(tilt=30, lean=lean, spin=50).to_board(np.array([[0, 0, 0], [0, 0, 100]]))

    assert start == pytest.approx((10, -20, 0))
    assert (end - start) / 100 == pytest.approx(direction, abs=1e-3)


def test_lean_without_tilt_changes_nothing_and_spin_turns_the_fins():
    assert place(lean=123).rotation() == pytest.approx(np.eye(3))
    assert place(spin=90).rotation() @ (1, 0, 0) == pytest.approx((0, 1, 0))


@pytest.fixture
def mi():
    mitsuba = pytest.importorskip("mitsuba", reason="Gruppe synth fehlt")
    mitsuba.set_variant("scalar_rgb")
    return mitsuba


def render(mi, spec):
    """Dart von der Seite, als RGBA."""
    scene = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 2, "hide_emitters": True},
        "sensor": {
            "type": "perspective",
            "fov": 40,
            "to_world": mi.ScalarTransform4f().look_at([0, -250, 70], [0, 0, 70], [0, 0, 1]),
            "sampler": {"type": "independent", "sample_count": 16},
            "film": {"type": "hdrfilm", "width": 160, "height": 160, "pixel_format": "rgba"},
        },
        "light": {"type": "constant"},
        **mitsuba_shapes(spec, Placement(BoardPoint(0, 0), 0, 0, 0)),
    }
    return np.array(mi.render(mi.load_dict(scene), seed=1))


def test_mitsuba_renders_specs_differently(mi):
    reference, other = render(mi, REFERENCE_DART), render(mi, OTHER)

    assert (reference[..., 3] > 0.5).sum() > 200
    assert np.abs(reference - other).max() > 0.2


@pytest.mark.parametrize(
    "change",
    [
        {"shaft_color": "#c8202a"},
        {"barrel_ring_color": "#1f62c9"},
        {"flight_pattern": "plain"},
        {"flight_pattern_color": "#f4f4f4"},
    ],
    ids=lambda change: next(iter(change)),
)
def test_colors_and_pattern_alone_show_in_the_render(mi, change):
    changed = replace(REFERENCE_DART, **change)

    assert np.abs(render(mi, REFERENCE_DART) - render(mi, changed)).max() > 0.1


def test_placement_reaches_the_meshes(mi):
    placement = place(tilt=30, lean=90)
    shapes = mitsuba_shapes(REFERENCE_DART, placement)
    points = np.concatenate([np.array(mi.traverse(s)["positions"]) for s in shapes.values()])
    axis = np.array((0.5, 0, np.cos(np.radians(30))))
    along = (points - (10, -20, 0)) @ axis
    tip = np.array(mi.traverse(shapes["dart_tip"])["positions"])

    assert tip[:SEGMENTS].mean(axis=0) == pytest.approx((10, -20, 0), abs=1e-3)
    assert along.min() == pytest.approx(0, abs=0.1)
    assert along.max() == pytest.approx(REFERENCE_DART.length, abs=1e-3)


def test_several_darts_fit_into_one_scene(mi):
    first = mitsuba_shapes(REFERENCE_DART, place(), "a")
    second = mitsuba_shapes(OTHER, place(tilt=10), "b")
    scene = mi.load_dict({"type": "scene", **first, **second})

    assert len(scene.shapes()) == len(first) + len(second)
