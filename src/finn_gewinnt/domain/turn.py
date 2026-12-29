"""Eine Aufnahme: bis zu 3 Darts und ihre Summe."""

from dataclasses import dataclass, replace
from enum import Enum

from finn_gewinnt.domain.board import BoardPoint, Score, score_at

MAX_DARTS = 3


class Confidence(Enum):
    SURE = "sicher"
    CLOSE = "knapp"
    UNCLEAR = "unklar"


@dataclass(frozen=True)
class Dart:
    """Ohne Punkt war die Position nicht bestimmbar, der Dart zählt dann 0."""

    point: BoardPoint | None = None
    cameras: int = 0
    confidence: Confidence = Confidence.UNCLEAR

    @property
    def score(self) -> Score | None:
        return score_at(self.point) if self.point else None


@dataclass(frozen=True)
class Turn:
    number: int = 1
    darts: tuple[Dart, ...] = ()

    @property
    def full(self) -> bool:
        return len(self.darts) >= MAX_DARTS

    @property
    def total(self) -> int:
        return sum(dart.score.points for dart in self.darts if dart.score)

    def add(self, dart: Dart) -> "Turn":
        """Weitere Darts in einer vollen Aufnahme zählen nicht."""
        return self if self.full else replace(self, darts=(*self.darts, dart))

    def following(self) -> "Turn":
        """Die nächste Aufnahme, eine leere bleibt bestehen."""
        return Turn(self.number + 1) if self.darts else self
