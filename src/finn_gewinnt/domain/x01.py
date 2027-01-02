"""501: Aus Spielern und Aufnahmen folgt der Spielstand."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, ClassVar, Self

from finn_gewinnt.domain.match import GameError, Match, OptionsError, Replay
from finn_gewinnt.domain.match import Standing as MatchStanding
from finn_gewinnt.domain.turn import MAX_DARTS, Dart

START_REST = 501
MIN_PLAY_ON_PLAYERS = 3


class PlayOnError(GameError):
    pass


class SingleOutError(GameError):
    pass


@dataclass(frozen=True)
class TurnResult:
    """Eine gewertete Aufnahme: nur die zählenden Darts und der Rest vor jedem."""

    player: str
    leg: int
    darts: tuple[Dart, ...]
    rests: tuple[int, ...]
    points: int
    bust: bool
    finish: bool
    dart_count: int  # für den Average


@dataclass(frozen=True)
class PlayerStanding:
    name: str
    rest: int
    legs: int
    darts_leg: int
    darts_game: int
    average_leg: float
    average_game: float
    last_turn: int | None  # Punkte der letzten gewerteten Aufnahme
    double_out: bool


@dataclass(frozen=True, kw_only=True)
class Standing(MatchStanding):
    """Stand im angezeigten Leg. Nach dem Spielende bleibt das letzte Leg stehen.

    Ist ein Leg gewertet und das Spiel nicht zu Ende, steht schon das nächste da:
    `leg_winner` und `finishes` sind dann leer.
    """

    players: tuple[PlayerStanding, ...]
    finishes: tuple[str, ...]  # in diesem Leg, in der Reihenfolge des Finishs

    @property
    def leg_winner(self) -> str | None:
        return self.finishes[0] if self.finishes else None

    @property
    def lead(self) -> int | None:
        """Vorsprung des Werfers auf den besten Gegner, der noch spielt, negativ: Rückstand."""
        rests = {p.name: p.rest for p in self.players if p.name not in self.finishes}
        own = next((p.rest for p in self.players if p.name == self.thrower), None)
        rests.pop(self.thrower, None)
        return min(rests.values()) - own if rests and own is not None else None

    @property
    def bust(self) -> bool:
        return self.current is not None and self.current.bust

    @property
    def finish(self) -> bool:
        return self.current is not None and self.current.finish


@dataclass(frozen=True)
class X01(Match):
    type: ClassVar[str] = "x01"

    play_on: bool = False  # bis alle fertig sind
    single_out: frozenset[str] = frozenset()  # Spieler, die ohne Double ausmachen

    def __post_init__(self) -> None:
        super().__post_init__()
        single_out = frozenset(name.strip() for name in self.single_out)
        object.__setattr__(self, "single_out", single_out)
        if not single_out <= set(self.players):
            raise SingleOutError("Single Out gibt es nur für Spieler im Spiel.")
        if self.play_on and (self.legs_to_win > 1 or len(self.players) < MIN_PLAY_ON_PLAYERS):
            raise PlayOnError(
                f'"Bis alle fertig sind" gibt es nur mit 1 Leg ab {MIN_PLAY_ON_PLAYERS} Spielern.'
            )

    @classmethod
    def from_options(
        cls, players: Iterable[str], legs_to_win: int, options: Mapping[str, Any]
    ) -> Self:
        play_on = options.get("play_on", False)
        single_out = options.get("single_out", ())
        if not isinstance(play_on, bool) or isinstance(single_out, str):
            raise OptionsError("Die Einstellungen passen nicht zu 501.")
        return cls(tuple(players), legs_to_win, play_on=play_on, single_out=frozenset(single_out))

    def options(self) -> dict[str, Any]:
        return {"play_on": self.play_on, "single_out": sorted(self.single_out)}

    def standing(self, current: Iterable[Dart] = ()) -> Standing:
        """Rechnet alle Aufnahmen durch, `current` zählt nur als Vorschau."""
        replay = _Replay(self)
        for darts in self.turns:
            replay.score(tuple(darts))
        preview = replay.preview(tuple(current)) if current and not replay.over else None
        return replay.standing(preview)


@dataclass
class _Score:
    """Mitgeführte Werte eines Spielers beim Durchrechnen."""

    name: str
    double_out: bool
    rest: int = START_REST
    legs: int = 0
    darts_leg: int = 0
    darts_game: int = 0
    points_leg: int = 0
    points_game: int = 0
    last_turn: int | None = None

    def count(self, result: TurnResult) -> None:
        self.rest -= result.points
        self.darts_leg += result.dart_count
        self.darts_game += result.dart_count
        self.points_leg += result.points
        self.points_game += result.points

    def new_leg(self) -> None:
        self.rest = START_REST
        self.darts_leg = 0
        self.points_leg = 0

    def standing(self) -> PlayerStanding:
        return PlayerStanding(
            self.name,
            self.rest,
            self.legs,
            self.darts_leg,
            self.darts_game,
            average(self.points_leg, self.darts_leg),
            average(self.points_game, self.darts_game),
            self.last_turn,
            self.double_out,
        )


@dataclass
class _Replay(Replay):
    game: X01
    finishes: list[str] = field(default_factory=list)
    turns: list[TurnResult] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.scores = [_Score(name, name not in self.game.single_out) for name in self.game.players]

    def score(self, darts: tuple[Dart, ...]) -> None:
        player = self.scores[self.thrower]
        result = self._evaluate(darts)
        self.turns.append(result)
        player.last_turn = result.points
        self._apply(result)
        if self.over:
            return
        if result.finish and not self.game.play_on:
            self.next_leg()
        else:
            self.next_thrower()

    def preview(self, darts: tuple[Dart, ...]) -> TurnResult:
        """Wertet die laufende Aufnahme, ohne weiterzugeben."""
        result = self._evaluate(darts)
        # Eine offene Aufnahme zählt für den Average erst die geworfenen Darts
        if not result.bust:
            result = replace(result, dart_count=len(result.darts))
        self._apply(result)
        return result

    def standing(self, current: TurnResult | None) -> Standing:
        return Standing(
            leg=self.leg,
            thrower=None if self.over and not current else self.game.players[self.thrower],
            players=tuple(score.standing() for score in self.scores),
            finishes=tuple(self.finishes),
            winner=self.finishes[0] if self.over else None,
            over=self.over,
            turns=tuple(self.turns),
            current=current,
        )

    def _evaluate(self, darts: tuple[Dart, ...]) -> TurnResult:
        player = self.scores[self.thrower]
        rest = player.rest
        rests = []
        bust = finish = False
        for dart in darts:
            rests.append(rest)
            score = dart.score
            if not score:
                continue
            rest -= score.points
            double = score.label == "BULL" or score.label.startswith("D")
            finish = rest == 0 and (double or not player.double_out)
            # Mit Double Out ist auch Rest 1 nicht mehr zu beenden
            bust = rest <= (1 if player.double_out else 0) and not finish
            if finish or bust:
                break
        return TurnResult(
            player.name,
            self.leg,
            darts[: len(rests)],
            tuple(rests),
            0 if bust else player.rest - rest,
            bust,
            finish,
            len(rests) if finish else MAX_DARTS,
        )

    def _apply(self, result: TurnResult) -> None:
        player = self.scores[self.thrower]
        player.count(result)
        if not result.finish:
            return
        player.legs += not self.finishes
        self.finishes.append(player.name)
        if self.game.play_on:
            self.over = len(self.game.players) - len(self.finishes) <= 1
        else:
            self.over = player.legs >= self.game.legs_to_win

    def next_leg(self) -> None:
        super().next_leg()
        self.finishes.clear()
        for score in self.scores:
            score.new_leg()

    def next_thrower(self) -> None:
        super().next_thrower()
        while self.scores[self.thrower].name in self.finishes:
            super().next_thrower()


def average(points: int, darts: int) -> float:
    return points / darts * MAX_DARTS if darts else 0.0
