from collections import Counter
from dataclasses import asdict, fields, replace
from itertools import combinations

import pytest

from tools.synth.dart_mesh import SHAFT_FLARE, build_parts
from tools.synth.model import REFERENCE_DART, DartSpec
from tools.synth.variants import TRAITS, traits, variants

SEEDS = range(10)
VALUES = {
    "flight_color": {"schwarz", "weiß", "rot", "grün", "bunt"},
    "flight_size": {"schmal", "groß"},
    "shaft_length": {"kurz", "lang"},
    "shaft_color": {"dunkel", "hell"},
    "barrel_diameter": {"dünn", "dick"},
    "barrel_color": {"dunkel", "hell"},
}
# Recherchierte Spannen in mm, Quellen in variants.py
SPANS = {
    "barrel_length": (43, 55),
    "barrel_diameter": (6.2, 8.0),
    "shaft_length": (33, 49),
    "flight_length": (41, 44),
    "flight_width": (24, 35),
}
# Grenzen der benannten Werte laut Quellen, in mm
MAX_SLIM_WIDTH = 24
MIN_LONG_SHAFT = 45


def test_traits_are_those_of_the_design():
    assert {name: set(values) for name, values in TRAITS.items()} == VALUES


@pytest.mark.parametrize("seed", SEEDS)
def test_40_variants_hit_every_value_equally_often(seed):
    named = [traits(spec) for spec in variants(40, seed)]

    assert len(named) == 40
    for name, values in VALUES.items():
        counts = Counter(entry[name] for entry in named)
        assert counts == dict.fromkeys(values, 40 // len(values))


@pytest.mark.parametrize("seed", SEEDS)
def test_traits_are_not_coupled(seed):
    named = [traits(spec) for spec in variants(40, seed)]

    for first, second in combinations(VALUES, 2):
        counts = Counter((entry[first], entry[second]) for entry in named)
        expected = 40 / len(VALUES[first]) / len(VALUES[second])
        for a in VALUES[first]:
            for b in VALUES[second]:
                assert abs(counts[a, b] - expected) <= 2, (first, a, second, b)


def test_uneven_counts_differ_by_at_most_one():
    named = [traits(spec) for spec in variants(23, 3)]

    assert len(named) == 23
    for name in VALUES:
        counts = Counter(entry[name] for entry in named).values()
        assert max(counts) - min(counts) <= 1


def test_measures_stay_within_researched_spans():
    for spec in variants(40, 1):
        for name, (low, high) in SPANS.items():
            assert low <= getattr(spec, name) <= high, name
        assert spec.shaft_diameter * SHAFT_FLARE <= spec.barrel_diameter
        build_parts(spec)


def test_named_values_stay_clearly_apart():
    assert TRAITS["flight_size"]["schmal"]["flight_width"] <= MAX_SLIM_WIDTH
    assert TRAITS["shaft_length"]["lang"]["shaft_length"] >= MIN_LONG_SHAFT


def test_only_trait_fields_differ_from_the_reference_apart_from_barrel_length():
    varied = {
        "barrel_length",
        "barrel_diameter",
        "barrel_color",
        "barrel_ring_color",
        "shaft_length",
        "shaft_color",
        "flight_length",
        "flight_width",
        "flight_pattern",
        "flight_color",
        "flight_pattern_color",
    }
    specs = variants(40, 1)

    # Zierringe hat nur der Referenzdart
    varied.add("barrel_accent_color")
    assert {s.barrel_accent_color for s in specs} == {None}
    assert not [p for p in build_parts(specs[0]) if p.name == "barrel_ring"]
    for field in fields(DartSpec):
        if field.name not in varied:
            assert {getattr(s, field.name) for s in specs} == {getattr(REFERENCE_DART, field.name)}
    assert len({s.barrel_length for s in specs}) == 1


def test_same_seed_gives_same_variants():
    assert variants(40, 7) == variants(40, 7)
    assert variants(40, 7) != variants(40, 8)


def test_traits_read_any_spec():
    other = replace(
        REFERENCE_DART,
        barrel_diameter=7.9,
        barrel_color="#d0d0c8",
        shaft_length=47,
        shaft_color="#f0f0f0",
        flight_width=25,
        flight_pattern="plain",
        flight_color="#c81e28",
    )

    assert traits(REFERENCE_DART) == {
        "flight_color": "schwarz",
        "flight_size": "groß",
        "shaft_length": "kurz",
        "shaft_color": "dunkel",
        "barrel_diameter": "dünn",
        "barrel_color": "dunkel",
    }
    assert traits(other) == {
        "flight_color": "rot",
        "flight_size": "schmal",
        "shaft_length": "lang",
        "shaft_color": "hell",
        "barrel_diameter": "dick",
        "barrel_color": "hell",
    }
    assert traits(replace(other, flight_pattern="colorful"))["flight_color"] == "bunt"
    assert "traits" not in asdict(other)
