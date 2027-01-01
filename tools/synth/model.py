"""Gemeinsame Typen der künstlichen Würfe, ohne Mitsuba nutzbar."""

from collections.abc import Sequence
from dataclasses import dataclass

from finn_gewinnt.vision.placement import Placement

FLIGHT_SHAPES = ("standard", "kite")
FLIGHT_PATTERNS = ("plain", "marble", "colorful")


@dataclass(frozen=True)
class DartSpec:
    """Maße in mm, Farben als "#rrggbb" (sRGB). Speicherbar mit `dataclasses.asdict` als JSON."""

    tip_length: float  # sichtbar vom Einstich bis zum Barrel
    tip_diameter: float
    tip_color: str
    barrel_length: float
    barrel_diameter: float
    barrel_color: str
    barrel_ring_color: str  # Griffrillen
    barrel_rings: int
    shaft_length: float  # vom Barrel bis zum Beginn der Flights
    shaft_diameter: float
    shaft_color: str
    flight_length: float
    flight_width: float  # von Spitze zu Spitze zweier gegenüberliegender Flügel
    flight_shape: str  # aus FLIGHT_SHAPES
    flight_pattern: str  # aus FLIGHT_PATTERNS
    flight_color: str  # bei "colorful" ohne Wirkung
    flight_pattern_color: str  # Adern bei "marble", bei "plain" und "colorful" ohne Wirkung
    # Zierringe im hinteren Barrel samt hellerem Abschnitt, None: Rillen auf der ganzen Länge
    barrel_accent_color: str | None = None

    @property
    def length(self) -> float:
        return self.tip_length + self.barrel_length + self.shaft_length + self.flight_length


# Der meist geworfene Dart, geschätzt an tests/fixtures/throw-01
REFERENCE_DART = DartSpec(
    tip_length=12.0,
    tip_diameter=2.3,
    tip_color="#6c605a",
    barrel_length=47.0,
    barrel_diameter=6.8,
    barrel_color="#4c4c46",
    barrel_ring_color="#3c4658",
    barrel_rings=6,
    shaft_length=39.0,
    shaft_diameter=3.4,
    shaft_color="#120605",
    flight_length=41.0,
    flight_width=38.0,
    flight_shape="standard",
    flight_pattern="marble",
    flight_color="#000000",
    flight_pattern_color="#d6f2fa",
    barrel_accent_color="#8a7a46",
)


Darts = Sequence[tuple[DartSpec, Placement]]
