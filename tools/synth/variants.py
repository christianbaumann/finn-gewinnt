"""Übliche Steeldarts als Varianten von `REFERENCE_DART`, ohne Mitsuba nutzbar.

Quellen der Maße (mm), abgerufen am 2026-12-29:

- Barrel: Dicke üblich 6,2 bis 8,0, Länge 43 bis 55; Schaft: kurz 33 bis 38, mittel 41 bis 49
  https://mydartfinder.pages.dev/articles/barrels/dart-dimensions-guide.html
- Schaft von Harrows: kurz 35, mittel 48
  https://dartsroom.co.uk/guides/dart-flights-and-stems/
- Flights: Standard 41 bis 44 hoch und 33 bis 35 breit, Slim 44 hoch und 24 breit
  https://www.skipjackdarts.com/dart-flight-size-chart-complete-guide-skipjack.html

Alle übrigen Maße bleiben die am Referenzdart geschätzten.
"""

from dataclasses import replace

import numpy as np

from tools.synth.model import REFERENCE_DART, DartSpec

# Nicht variiert, damit sich nur die benannten Eigenschaften unterscheiden.
# 50 ist der Median der Quelle, die 47 des Referenzdarts sind nur geschätzt.
BARREL_LENGTH = 50.0

FLIGHT_COLORS = {"schwarz": "#0c0c0e", "weiß": "#f2f2f2", "rot": "#d8262c", "grün": "#1e9e4a"}
COLORFUL = "bunt"

# Je Eigenschaft die benannten Werte mit den Feldern des `DartSpec`
TRAITS = {
    "flight_color": {
        **{
            name: {"flight_pattern": "plain", "flight_color": color, "flight_pattern_color": color}
            for name, color in FLIGHT_COLORS.items()
        },
        # "colorful" beachtet keine der beiden Farben
        COLORFUL: {"flight_pattern": "colorful"},
    },
    "flight_size": {
        "schmal": {"flight_length": 44.0, "flight_width": 24.0},
        "groß": {"flight_length": 42.0, "flight_width": 35.0},
    },
    # 48 ist bei Harrows "medium", zählt aber als lang: dartsroom nennt "long" ab 45
    "shaft_length": {"kurz": {"shaft_length": 35.0}, "lang": {"shaft_length": 48.0}},
    "shaft_color": {"dunkel": {"shaft_color": "#101012"}, "hell": {"shaft_color": "#e6e6e2"}},
    "barrel_diameter": {"dünn": {"barrel_diameter": 6.3}, "dick": {"barrel_diameter": 8.0}},
    "barrel_color": {
        "dunkel": {"barrel_color": "#35353a", "barrel_ring_color": "#202024"},
        "hell": {"barrel_color": "#bdbab2", "barrel_ring_color": "#86837c"},
    },
}

# So viele Mischungen je Eigenschaft, die am wenigsten gekoppelte gewinnt
SHUFFLES = 500


def _coupling(column: np.ndarray, others: list[np.ndarray]) -> float:
    """Wie ungleich die Wertepaare mit den früheren Eigenschaften verteilt sind."""
    total = 0.0
    for other in others:
        pairs = np.zeros((column.max() + 1, other.max() + 1))
        np.add.at(pairs, (column, other), 1)
        expected = np.outer(pairs.sum(1), pairs.sum(0)) / len(column)
        total += ((pairs - expected) ** 2).sum()
    return total


def variants(count: int, seed: int) -> list[DartSpec]:
    """`count` Darts, je Eigenschaft alle Werte möglichst gleich oft und voneinander unabhängig."""
    rng = np.random.default_rng(seed)
    columns: list[np.ndarray] = []
    for values in TRAITS.values():
        # Zufällige Reihenfolge, damit der Rest nicht immer dieselben Werte bevorzugt
        balanced = rng.permutation(len(values))[np.arange(count) % len(values)]
        shuffles = [rng.permutation(balanced) for _ in range(SHUFFLES)]
        columns.append(min(shuffles, key=lambda column: _coupling(column, columns)))
    specs = []
    for picks in zip(*columns, strict=True):
        # Zierringe hat nur der Referenzdart
        changes = {"barrel_length": BARREL_LENGTH, "barrel_accent_color": None}
        for values, pick in zip(TRAITS.values(), picks, strict=True):
            changes |= list(values.values())[pick]
        specs.append(replace(REFERENCE_DART, **changes))
    return specs


def _rgb(color: str) -> np.ndarray:
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)])


def _nearest(field: str, spec: DartSpec, name: str) -> str:
    """Name des Werts, dessen Maß oder Farbe dem des Darts am nächsten liegt."""
    actual = getattr(spec, field)
    convert = _rgb if isinstance(actual, str) else np.array
    return min(
        (value for value in TRAITS[name] if field in TRAITS[name][value]),
        key=lambda value: np.linalg.norm(convert(TRAITS[name][value][field]) - convert(actual)),
    )


def traits(spec: DartSpec) -> dict[str, str]:
    """Benannte Eigenschaften eines beliebigen Darts, für die Auswertung je Eigenschaft."""
    fields = {
        "flight_color": "flight_color",
        "flight_size": "flight_width",
        "shaft_length": "shaft_length",
        "shaft_color": "shaft_color",
        "barrel_diameter": "barrel_diameter",
        "barrel_color": "barrel_color",
    }
    named = {name: _nearest(field, spec, name) for name, field in fields.items()}
    if spec.flight_pattern == "colorful":
        named["flight_color"] = COLORFUL
    return named
