"""Gemeinsame Typen der künstlichen Würfe, ohne Mitsuba nutzbar.

Körperkoordinaten eines Darts in mm: Einstich im Ursprung, die Achse läuft entlang +z zu den
Flights. Die Scheibe hat x nach rechts, y zur 20 und z aus der Scheibe heraus.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from finn_gewinnt.domain.board import BoardPoint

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
    tip_color="#808080",
    barrel_length=47.0,
    barrel_diameter=6.8,
    barrel_color="#4a484e",
    barrel_ring_color="#464c74",
    barrel_rings=5,
    shaft_length=39.0,
    shaft_diameter=3.4,
    shaft_color="#120605",
    flight_length=41.0,
    flight_width=38.0,
    flight_shape="standard",
    flight_pattern="marble",
    flight_color="#08080a",
    flight_pattern_color="#c4e0e2",
    barrel_accent_color="#c29a3e",
)


def _rotate_x(degrees: float) -> np.ndarray:
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _rotate_z(degrees: float) -> np.ndarray:
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


@dataclass(frozen=True)
class Placement:
    point: BoardPoint  # Einstich
    tilt: float  # Grad gegen die Scheibennormale
    lean: float  # Richtung der Neigung, Grad im Uhrzeigersinn ab der 20
    spin: float  # Drehung um die eigene Achse, Grad gegen den Uhrzeigersinn von den Flights aus

    def rotation(self) -> np.ndarray:
        """3x3, Körper nach Scheibe: erst `spin`, dann auf kürzestem Weg nach `lean` kippen.

        Ohne Neigung zeigt der erste Flügel bei `spin` 0 entlang +x.
        """
        swing = _rotate_z(-self.lean) @ _rotate_x(-self.tilt) @ _rotate_z(self.lean)
        return swing @ _rotate_z(self.spin)

    def to_board(self, points: np.ndarray) -> np.ndarray:
        """Körperpunkte (N, 3) nach Scheibe (N, 3) in mm."""
        return points @ self.rotation().T + (self.point.x, self.point.y, 0)


Darts = Sequence[tuple[DartSpec, Placement]]
