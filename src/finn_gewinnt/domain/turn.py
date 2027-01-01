"""Eine Aufnahme: bis zu 3 Darts und ihre Summe."""

from dataclasses import dataclass, replace
from enum import Enum

from finn_gewinnt.domain.board import BoardPoint, Score, score_at

MAX_DARTS = 3


class Confidence(Enum):
    SURE = "sicher"
    CLOSE = "knapp"
    UNCLEAR = "unklar"


class TurnFullError(Exception):
    pass


class UnknownDartError(Exception):
    pass


@dataclass(frozen=True)
class Correction:
    """Von Hand gesetzte Position, ohne Punkt ein Abpraller mit 0."""

    point: BoardPoint | None = None


BOUNCE = Score("0", 0)


@dataclass(frozen=True)
class Dart:
    """Ohne Punkt war die Position nicht bestimmbar, der Dart zählt dann 0.

    Die erkannten Werte bleiben neben der Korrektur erhalten.
    """

    point: BoardPoint | None = None
    cameras: int = 0
    confidence: Confidence = Confidence.UNCLEAR
    correction: Correction | None = None
    by_hand: bool = False  # ergänzt, nicht erkannt
    check: bool = False  # "bitte prüfen", entfällt nach einer Korrektur

    @property
    def position(self) -> BoardPoint | None:
        """Gültige Position, eine Korrektur geht vor."""
        return self.correction.point if self.correction else self.point

    @property
    def score(self) -> Score | None:
        if self.position:
            return score_at(self.position)
        return BOUNCE if self.correction else None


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

    def correct(self, index: int, correction: Correction) -> "Turn":
        darts = list(self.darts)
        darts[index] = replace(self._dart(index), correction=correction, check=False)
        return replace(self, darts=tuple(darts))

    def remove(self, index: int) -> "Turn":
        self._dart(index)
        return replace(self, darts=self.darts[:index] + self.darts[index + 1 :])

    def _dart(self, index: int) -> Dart:
        if not 0 <= index < len(self.darts):
            raise UnknownDartError(f"Dart {index + 1} gibt es nicht.")
        return self.darts[index]

    def following(self) -> "Turn":
        """Die nächste Aufnahme, eine leere bleibt bestehen."""
        return Turn(self.number + 1) if self.darts else self
