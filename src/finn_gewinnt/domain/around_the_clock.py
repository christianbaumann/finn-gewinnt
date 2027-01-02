"""Around the Clock: Jeder arbeitet die Ziele ab.

Das Leg gewinnt, wer zuerst alle hat, bei "1 Dart" und "3 Darts" wer am meisten trifft.
"""

import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, ClassVar, Self

from finn_gewinnt.domain.board import SECTORS, is_inner_single, is_outer_single
from finn_gewinnt.domain.match import (
    Match,
    NoTiebreakError,
    OptionsError,
    Replay,
    TiebreakError,
)
from finn_gewinnt.domain.match import Standing as MatchStanding
from finn_gewinnt.domain.turn import MAX_DARTS, Dart

BULL = 25  # als Ziel
PREVIEW = 3  # so viele nächste Ziele stehen im Spielstand
SEED_RANGE = 2**32

FIELDS = ("double", "single", "inner", "outer", "triple")
# Ziel rückt nach jedem Dart oder jeder Aufnahme weiter, die meisten Treffer gewinnen
MOST_HITS = ("one_dart", "three_darts")
# Modus -> nötige Treffer je Aufnahme, None: keine
MODES = {"until_hit": None, **dict.fromkeys(MOST_HITS), "need_1": 1, "need_2": 2, "need_3": 3}
ORDERS = ("up", "down", "clockwise", "counterclockwise", "random")
RANDOMS = ("redraw", "shuffle")  # laufend neu ziehen, einmal je Spiel mischen

_UP = tuple(range(1, 21))
_CLOCKWISE = (*SECTORS[1:], SECTORS[0])
_NUMBERS = {
    "up": _UP,
    "down": _UP[::-1],
    "clockwise": _CLOCKWISE,
    "counterclockwise": (*_CLOCKWISE[-2::-1], _CLOCKWISE[-1]),
    "random": _UP,
}


def _is_hit(field_: str, target: int, dart: Dart) -> bool:
    score = dart.score
    if not score:
        return False
    if target == BULL:
        return score.label == ("BULL" if field_ == "double" else "25")
    if field_ in ("double", "triple"):
        return score.label == f"{field_[0].upper()}{target}"
    if score.label != str(target):
        return False
    if field_ == "inner":
        return is_inner_single(dart.position)
    return field_ != "outer" or is_outer_single(dart.position)


@dataclass(frozen=True)
class TurnResult:
    """Eine gewertete Aufnahme."""

    player: str
    leg: int
    darts: tuple[Dart, ...]  # nur die zählenden
    throws: tuple[tuple[int, bool], ...]  # Ziel und Treffer je Dart, samt fehlender
    finish: bool  # wer zuerst alle hat: diese Aufnahme gewinnt das Leg
    decided: bool = False  # meiste Treffer: mit dem Ziehen steht der Sieger fest


@dataclass(frozen=True)
class PlayerStanding:
    name: str
    legs: int
    target: int | None  # None: alle geschafft
    upcoming: tuple[int, ...]  # leer bei "laufend neu ziehen"
    open: int
    hits: int  # im Leg
    darts: int  # im Leg


@dataclass(frozen=True, kw_only=True)
class Standing(MatchStanding):
    field: str  # Art des Felds, für die Ansage
    players: tuple[PlayerStanding, ...]

    @property
    def finish(self) -> bool:
        return self.current is not None and self.current.finish


@dataclass(frozen=True)
class TargetStatistics:
    target: int
    hits: int
    darts: int


@dataclass(frozen=True)
class PlayerStatistics:
    name: str
    legs: int
    hits: int
    darts: int
    targets: tuple[TargetStatistics, ...]  # über alle Legs


@dataclass(frozen=True)
class AroundTheClock(Match):
    type: ClassVar[str] = "around_the_clock"

    field: str = "double"
    mode: str = "until_hit"
    order: str = "up"
    random: str = "redraw"  # gilt nur bei order "random"
    bull: bool = True  # bei Triple nie
    seed: int = 0
    # Wahl beim Stechen: Zahl der Aufnahmen bis dahin und der Sieger
    tiebreaks: tuple[tuple[int, str], ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "tiebreaks", tuple((turn, name) for turn, name in self.tiebreaks))
        choices = (
            (self.field, FIELDS),
            (self.mode, tuple(MODES)),
            (self.order, ORDERS),
            (self.random, RANDOMS),
        )
        if not (
            all(isinstance(value, str) and value in allowed for value, allowed in choices)
            and isinstance(self.bull, bool)
            and type(self.seed) is int
            and all(type(turn) is int and name in self.players for turn, name in self.tiebreaks)
        ):
            raise OptionsError("Die Einstellungen passen nicht zu Around the Clock.")

    @classmethod
    def from_options(
        cls, players: Iterable[str], legs_to_win: int, options: Mapping[str, Any]
    ) -> Self:
        known = {"field", "mode", "order", "random", "bull", "seed", "tiebreaks"}
        if not set(options) <= known:
            raise OptionsError("Die Einstellungen passen nicht zu Around the Clock.")
        values = {"seed": random.randrange(SEED_RANGE), **options}
        return cls(tuple(players), legs_to_win, **values)

    def options(self) -> dict[str, Any]:
        return {
            "field": self.field,
            "mode": self.mode,
            "order": self.order,
            "random": self.random,
            "bull": self.bull,
            "seed": self.seed,
            "tiebreaks": [list(choice) for choice in self.tiebreaks],
        }

    @property
    def redraws(self) -> bool:
        return self.order == "random" and self.random == "redraw"

    def targets(self) -> tuple[int, ...]:
        """Alle Ziele in Spielreihenfolge, bei "laufend neu ziehen" aufsteigend."""
        numbers = _NUMBERS[self.order]
        if self.bull and self.field != "triple":
            numbers = (BULL, *numbers) if self.order == "down" else (*numbers, BULL)
        if self.order == "random" and self.random == "shuffle":
            return tuple(random.Random(str(self.seed)).sample(numbers, len(numbers)))
        return numbers

    def choose_winner(self, name: str) -> Self:
        tie = self.standing().tie
        if not tie:
            raise NoTiebreakError("Es gibt kein Stechen.")
        if name not in tie:
            raise TiebreakError(f"{name} ist am Stechen nicht beteiligt.")
        return replace(self, tiebreaks=(*self.tiebreaks, (len(self.turns), name)))

    def undo(self) -> tuple[Self, tuple[Dart, ...]]:
        """Eine Wahl beim Stechen zuerst, ohne Darts."""
        if self.tiebreaks and self.tiebreaks[-1][0] == len(self.turns):
            return replace(self, tiebreaks=self.tiebreaks[:-1]), ()
        return super().undo()

    def standing(self, current: Iterable[Dart] = ()) -> Standing:
        replay = _Replay(self)
        for darts in self.turns:
            replay.score(tuple(darts))
        preview = None
        if current and not (replay.over or replay.tie):
            preview = replay.play(tuple(current), final=False)
        return replay.standing(preview)


def statistics(game: AroundTheClock) -> tuple[PlayerStatistics, ...]:
    """In Rangfolge: Legs, dann im letzten Leg wenigste offene Ziele und meiste Treffer."""
    standing = game.standing()
    result = []
    for player in sorted(standing.players, key=lambda p: (-p.legs, p.open, -p.hits)):
        counts = {target: [0, 0] for target in game.targets()}
        for turn in standing.turns:
            if turn.player == player.name:
                for target, hit in turn.throws:
                    counts[target][0] += hit
                    counts[target][1] += 1
        targets = tuple(TargetStatistics(target, *count) for target, count in counts.items())
        result.append(
            PlayerStatistics(
                player.name,
                player.legs,
                sum(t.hits for t in targets),
                sum(t.darts for t in targets),
                targets,
            )
        )
    return tuple(result)


@dataclass
class _Score:
    name: str
    legs: int = 0
    pending: list[int] = field(default_factory=list)  # in dieser Runde, vorn das Ziel
    failed: list[int] = field(default_factory=list)  # erst in der nächsten Runde
    draws: int = 0
    hits: int = 0
    darts: int = 0


@dataclass
class _Replay(Replay):
    game: AroundTheClock
    turns: list[TurnResult] = field(default_factory=list)
    winner: str | None = None  # des Spiels
    tie: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        self.most_hits = self.game.mode in MOST_HITS
        self.scores = [_Score(name) for name in self.game.players]
        self._new_targets()

    def score(self, darts: tuple[Dart, ...]) -> None:
        result = self.play(darts, final=True)
        self.turns.append(result)
        leg_over = result.finish
        if self.most_hits and not any(score.pending for score in self.scores):
            leg_over = self._decide()
            if not leg_over:
                return
        if self.over:
            return
        if leg_over:
            self.next_leg()
            self._new_targets()
        else:
            self.next_thrower()

    def _leaders(self) -> tuple[str, ...]:
        best = max(score.hits for score in self.scores)
        return tuple(score.name for score in self.scores if score.hits == best)

    def _decide(self) -> bool:
        """Alle Ziele beworfen. Ohne Sieger wartet das Stechen auf die Wahl."""
        leaders = self._leaders()
        if len(leaders) == 1:
            self.turns[-1] = replace(self.turns[-1], decided=True)
            winner = leaders[0]
        else:
            winner = dict(self.game.tiebreaks).get(len(self.turns))
            if winner not in leaders:
                self.tie = leaders
                return False
        self._win(next(score for score in self.scores if score.name == winner))
        return True

    def _win(self, score: _Score) -> None:
        score.legs += 1
        if score.legs >= self.game.legs_to_win:
            self.over, self.winner = True, score.name

    def play(self, darts: tuple[Dart, ...], final: bool) -> TurnResult:
        """Ohne `final` eine Vorschau: fehlende Darts und das Ende der Aufnahme zählen nicht."""
        player = self.scores[self.thrower]
        needed = MODES[self.game.mode]
        throws = []
        hits = counted = 0
        for dart in darts:
            if not player.pending:
                break
            target = player.pending[0]
            hit = _is_hit(self.game.field, target, dart)
            throws.append((target, hit))
            counted += 1
            hits += hit
            if needed is None:
                if self.game.mode == "one_dart" or (hit and not self.most_hits):
                    self._advance(done=True)
            # Das letzte offene Ziel beendet das Leg sofort, spätere Darts zählen nicht
            elif hits == needed and len(player.pending) + len(player.failed) == 1:
                self._advance(done=True)
        finish = not player.pending and not self.most_hits
        if final and player.pending:
            for _ in range(MAX_DARTS - counted):
                if not player.pending:
                    break
                throws.append((player.pending[0], False))
                if self.game.mode == "one_dart":
                    self._advance(done=True)
            if needed is not None:
                self._advance(done=hits >= needed)
            elif self.game.mode == "three_darts":
                self._advance(done=True)
        player.hits += hits
        player.darts += len(throws)
        if finish:
            self._win(player)
        return TurnResult(player.name, self.leg, darts[:counted], tuple(throws), finish)

    def standing(self, current: TurnResult | None) -> Standing:
        return Standing(
            field=self.game.field,
            leg=self.leg,
            thrower=None
            if self.tie or (self.over and not current)
            else self.game.players[self.thrower],
            players=tuple(self._player(score) for score in self.scores),
            winner=self.winner,
            over=self.over,
            turns=tuple(self.turns),
            current=current,
            tie=self.tie,
        )

    def _player(self, score: _Score) -> PlayerStanding:
        upcoming = () if self.game.redraws else (*score.pending[1:], *score.failed)
        return PlayerStanding(
            score.name,
            score.legs,
            score.pending[0] if score.pending else None,
            upcoming[:PREVIEW],
            len(score.pending) + len(score.failed),
            score.hits,
            score.darts,
        )

    def _new_targets(self) -> None:
        for index, score in enumerate(self.scores):
            score.pending = list(self.game.targets())
            score.failed = []
            score.draws = score.hits = score.darts = 0
            self._draw(index)

    def _advance(self, done: bool) -> None:
        player = self.scores[self.thrower]
        target = player.pending.pop(0)
        if not done:
            player.failed.append(target)
        if not player.pending:
            player.pending, player.failed = player.failed, []
        self._draw(self.thrower, blocked=None if done else target)

    def _draw(self, index: int, blocked: int | None = None) -> None:
        """Bei "laufend neu ziehen": holt ein Ziel der Runde nach vorn, wiederholbar."""
        score = self.scores[index]
        if not (self.game.redraws and score.pending):
            return
        # Das eben verfehlte Ziel nicht gleich wieder, solange es andere gibt
        choices = [target for target in score.pending if target != blocked] or score.pending
        draw = random.Random(f"{self.game.seed}-{self.leg}-{index}-{score.draws}")
        pick = draw.choice(choices)
        score.draws += 1
        score.pending.remove(pick)
        score.pending.insert(0, pick)
