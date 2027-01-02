"""Cricket, Tac Tics und Random Cricket: Regeln, Spielstand und Werte je Spieler."""

import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, Self

from finn_gewinnt.domain.board import OUTER_BULL_POINTS, SECTORS
from finn_gewinnt.domain.match import Match, OptionsError, Replay
from finn_gewinnt.domain.match import Standing as MatchStanding
from finn_gewinnt.domain.turn import MAX_DARTS, Dart

BULL = OUTER_BULL_POINTS  # Ziel Bull und seine Punkte
CLOSED = 3  # Marks
RANDOM_TARGETS = 7
FIXED_TARGETS = {
    "cricket": (*range(20, 14, -1), BULL),
    "tactics": (*range(20, 9, -1), BULL),
}
VARIANTS = (*FIXED_TARGETS, "random")
SCORINGS = ("standard", "cut_throat", "no_score")
OPTION_KEYS = frozenset(("variant", "scoring", "targets"))
INVALID = "Die Einstellungen passen nicht zu Cricket."


def _descending(targets: Iterable[int]) -> tuple[int, ...]:
    """Zahlen absteigend, Bull zuletzt."""
    return tuple(sorted(targets, key=lambda target: (target == BULL, -target)))


def _hit(dart: Dart) -> tuple[int, int] | None:
    """Ziel und Marks eines Darts."""
    score = dart.score
    if not score or not score.points:
        return None
    if score.label in ("25", "BULL"):
        return BULL, 1 if score.label == "25" else 2
    number = int(score.label.lstrip("DT"))
    return number, score.points // number


@dataclass(frozen=True)
class TurnResult:
    """Eine gewertete Aufnahme. `marks` zählt nur, was schließt oder punktet."""

    player: str
    leg: int
    darts: tuple[Dart, ...]
    marks: int
    dart_count: int  # für MPR


@dataclass(frozen=True)
class PlayerStanding:
    name: str
    marks: tuple[int, ...]  # je Ziel, höchstens 3
    points: int
    legs: int
    mpr: float  # über alle Legs


@dataclass(frozen=True, kw_only=True)
class Standing(MatchStanding):
    """Stand im angezeigten Leg. Nach dem Spielende bleibt das letzte Leg stehen."""

    players: tuple[PlayerStanding, ...]
    leg_winner: str | None  # nur als Vorschau oder nach dem letzten Leg


@dataclass(frozen=True)
class PlayerStatistics:
    name: str
    legs: int
    mpr: float
    best_turn: int  # in Marks
    points: int
    marks: int


@dataclass(frozen=True)
class Cricket(Match):
    type: ClassVar[str] = "cricket"

    variant: str = "cricket"
    scoring: str = "standard"
    targets: tuple[int, ...] = ()  # leer: fest je Spiel oder gezogen

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.variant not in VARIANTS or self.scoring not in SCORINGS:
            raise OptionsError(INVALID)
        object.__setattr__(self, "targets", self._checked_targets())

    def _checked_targets(self) -> tuple[int, ...]:
        fixed = FIXED_TARGETS.get(self.variant)
        pool = (*SECTORS, BULL)
        if not isinstance(self.targets, list | tuple) or not all(
            type(target) is int and target in pool for target in self.targets
        ):
            raise OptionsError(INVALID)
        if not self.targets:
            return fixed or _descending(random.sample(pool, RANDOM_TARGETS))
        targets = _descending(set(self.targets))
        valid = targets == fixed if fixed else len(targets) == RANDOM_TARGETS
        if not valid or len(targets) != len(self.targets):
            raise OptionsError(INVALID)
        return targets

    @classmethod
    def from_options(
        cls, players: Iterable[str], legs_to_win: int, options: Mapping[str, Any]
    ) -> Self:
        if not set(options) <= OPTION_KEYS:
            raise OptionsError(INVALID)
        return cls(tuple(players), legs_to_win, **options)

    def options(self) -> dict[str, Any]:
        return {"variant": self.variant, "scoring": self.scoring, "targets": list(self.targets)}

    def standing(self, current: Iterable[Dart] = ()) -> Standing:
        replay = self._replay()
        current = tuple(current)
        preview = replay.preview(current) if current and not replay.over else None
        return replay.standing(preview)

    def _replay(self) -> "_Replay":
        replay = _Replay(self)
        for darts in self.turns:
            replay.score(tuple(darts))
        return replay

    def statistics(self) -> tuple[PlayerStatistics, ...]:
        """Über alle Legs, in der Reihenfolge der Rangliste."""
        replay = self._replay()
        fewest = -1 if self.scoring == "cut_throat" else 1
        players = []
        for score in replay.scores:
            turns = [turn for turn in replay.turns if turn.player == score.name]
            players.append(
                PlayerStatistics(
                    score.name,
                    score.legs,
                    score.mpr,
                    max((turn.marks for turn in turns), default=0),
                    score.total_points,
                    score.total_marks,
                )
            )
        return tuple(sorted(players, key=lambda p: (-p.legs, -fewest * p.points, -p.marks)))


@dataclass
class _Score:
    """Mitgeführte Werte eines Spielers beim Durchrechnen."""

    name: str
    marks: dict[int, int]
    points: int = 0
    legs: int = 0
    total_points: int = 0
    total_marks: int = 0
    darts: int = 0

    @property
    def mpr(self) -> float:
        return self.total_marks / self.darts * MAX_DARTS if self.darts else 0.0

    def closed(self, target: int) -> bool:
        return self.marks[target] >= CLOSED

    def add_points(self, points: int) -> None:
        self.points += points
        self.total_points += points

    def standing(self) -> PlayerStanding:
        return PlayerStanding(
            self.name, tuple(self.marks.values()), self.points, self.legs, self.mpr
        )


@dataclass
class _Replay(Replay):
    game: Cricket
    leg_winner: str | None = None
    turns: list[TurnResult] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.scores = [
            _Score(name, dict.fromkeys(self.game.targets, 0)) for name in self.game.players
        ]

    def score(self, darts: tuple[Dart, ...]) -> None:
        self.turns.append(self._apply(darts, MAX_DARTS))
        if self.over:
            return
        if self.leg_winner:
            self.next_leg()
        else:
            self.next_thrower()

    def preview(self, darts: tuple[Dart, ...]) -> TurnResult:
        """Wertet die laufende Aufnahme, ohne weiterzugeben."""
        return self._apply(darts, len(darts))

    def _apply(self, darts: tuple[Dart, ...], dart_count: int) -> TurnResult:
        thrower = self.scores[self.thrower]
        marks = sum(self._throw(thrower, dart) for dart in darts)
        winner = next((score for score in self.scores if self._wins(score)), None)
        if winner:
            self.leg_winner = winner.name
            winner.legs += 1
            self.over = winner.legs >= self.game.legs_to_win
            # Wer ausmacht, braucht die übrigen Darts nicht
            if winner is thrower:
                dart_count = len(darts)
        thrower.darts += dart_count
        return TurnResult(thrower.name, self.leg, darts, marks, dart_count)

    def _throw(self, thrower: _Score, dart: Dart) -> int:
        """Die Marks, die schließen oder punkten."""
        hit = _hit(dart)
        if not hit or hit[0] not in self.game.targets:
            return 0
        target, marks = hit
        closing = min(marks, CLOSED - thrower.marks[target])
        thrower.marks[target] += closing
        counted = closing
        opponents = [s for s in self.scores if s is not thrower and not s.closed(target)]
        excess = marks - closing
        if excess and opponents and self.game.scoring != "no_score":
            for score in opponents if self.game.scoring == "cut_throat" else [thrower]:
                score.add_points(excess * target)
            counted += excess
        thrower.total_marks += counted
        return counted

    def _wins(self, score: _Score) -> bool:
        if not all(map(score.closed, self.game.targets)):
            return False
        if self.game.scoring == "standard":
            return score.points == max(other.points for other in self.scores)
        if self.game.scoring == "cut_throat":
            return score.points == min(other.points for other in self.scores)
        return True

    def standing(self, current: TurnResult | None) -> Standing:
        return Standing(
            leg=self.leg,
            thrower=None if self.over and not current else self.game.players[self.thrower],
            players=tuple(score.standing() for score in self.scores),
            leg_winner=self.leg_winner,
            winner=self.leg_winner if self.over else None,
            over=self.over,
            turns=tuple(self.turns),
            current=current,
        )

    def next_leg(self) -> None:
        super().next_leg()
        self.leg_winner = None
        for score in self.scores:
            score.marks = dict.fromkeys(self.game.targets, 0)
            score.points = 0
