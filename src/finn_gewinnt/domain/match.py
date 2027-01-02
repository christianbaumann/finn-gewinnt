"""Was jede Spielart teilt: Spieler, Legs, Aufnahmen, Rückgängig und Fehler.

Eine Spielart ist eine unveränderliche Unterklasse von `Match`, eingetragen in
`domain/games.py`. Gespeichert werden nur Einstellungen und Aufnahmen, der Stand
wird daraus berechnet.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any, ClassVar, Self

from finn_gewinnt.domain.turn import Dart

MAX_PLAYERS = 4
# Als Teil einer URL fallen sie weg, der Spieler ließe sich nicht mehr entfernen
RESERVED_NAMES = (".", "..")


class GameError(Exception):
    pass


class PlayerCountError(GameError):
    pass


class EmptyNameError(GameError):
    pass


class ReservedNameError(GameError):
    pass


class DuplicatePlayerError(GameError):
    pass


class LegsError(GameError):
    pass


class OptionsError(GameError):
    pass


class GameOverError(GameError):
    pass


class NothingToUndoError(GameError):
    pass


class TiebreakError(GameError):
    """Während des Stechens gilt nur die Wahl unter den Gleichen."""


class NoTiebreakError(GameError):
    pass


def check_name(name: str) -> None:
    if not name:
        raise EmptyNameError("Jeder Spieler braucht einen Namen.")
    if name in RESERVED_NAMES:
        raise ReservedNameError(f'"{name}" geht nicht als Name.')


@dataclass(frozen=True, kw_only=True)
class Standing:
    """Was von jedem Stand gebraucht wird, jede Spielart ergänzt ihre Werte."""

    leg: int
    thrower: str | None  # None erst, wenn auch die letzte Aufnahme gewertet ist
    winner: str | None
    over: bool
    turns: tuple[Any, ...]  # gewertete Aufnahmen
    current: Any | None  # Vorschau der laufenden Aufnahme
    tie: tuple[str, ...] = ()  # Stechen: Gleiche, unter denen zu wählen ist


@dataclass(frozen=True)
class Match(ABC):
    """Felder einer Spielart brauchen eine Vorgabe und stehen in `options()`."""

    type: ClassVar[str]  # Name in Speicher und API, zugleich Name der Module für die Anzeige

    players: tuple[str, ...]  # in Startreihenfolge
    legs_to_win: int
    turns: tuple[tuple[Dart, ...], ...] = ()

    def __post_init__(self) -> None:
        if not 1 <= len(self.players) <= MAX_PLAYERS:
            raise PlayerCountError(f"Es spielen 1 bis {MAX_PLAYERS} Spieler.")
        names = tuple(name.strip() for name in self.players)
        object.__setattr__(self, "players", names)
        for name in names:
            check_name(name)
        if len(set(names)) < len(names):
            raise DuplicatePlayerError("Jeder Name darf nur einmal vorkommen.")
        if self.legs_to_win < 1:
            raise LegsError("Es braucht mindestens 1 Gewinn-Leg.")

    @classmethod
    def from_options(
        cls, players: Iterable[str], legs_to_win: int, options: Mapping[str, Any]
    ) -> Self:
        """Aus Speicher und API. Fehlendes bekommt die Vorgabe, auch gezogener Zufall."""
        return cls(tuple(players), legs_to_win, turns=(), **options)

    def options(self) -> dict[str, Any]:
        """Alles außer Spielern, Legs und Aufnahmen, als JSON speicherbar."""
        return {}

    def finish_turn(self, darts: Iterable[Dart]) -> Self:
        standing = self.standing()
        if standing.over:
            raise GameOverError("Das Spiel ist zu Ende.")
        if standing.tie:
            raise TiebreakError("Erst den Sieger des Stechens wählen.")
        return replace(self, turns=(*self.turns, tuple(darts)))

    def undo(self) -> tuple[Self, tuple[Dart, ...]]:
        """Das Spiel ohne die letzte Aufnahme und deren Darts."""
        if not self.turns:
            raise NothingToUndoError("Es gibt keine Aufnahme zum Zurückholen.")
        return replace(self, turns=self.turns[:-1]), self.turns[-1]

    def choose_winner(self, name: str) -> Self:
        """Der Sieger des Stechens, nur für Spielarten, die eines kennen."""
        raise NoTiebreakError("Es gibt kein Stechen.")

    @abstractmethod
    def standing(self, current: Iterable[Dart] = ()) -> Standing:
        """Rechnet alle Aufnahmen durch, `current` zählt nur als Vorschau."""


@dataclass
class Replay:
    """Reihenfolge beim Durchrechnen: jedes Leg beginnt der Nächste."""

    game: Match
    leg: int = 1
    thrower: int = 0
    over: bool = False

    def next_leg(self) -> None:
        self.leg += 1
        self.thrower = (self.leg - 1) % len(self.game.players)

    def next_thrower(self) -> None:
        self.thrower = (self.thrower + 1) % len(self.game.players)
