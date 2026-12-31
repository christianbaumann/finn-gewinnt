"""Werte je Spieler und Rangliste, berechnet aus allen gewerteten Aufnahmen."""

from dataclasses import dataclass

from finn_gewinnt.domain.board import BULL_POINTS
from finn_gewinnt.domain.game import START_REST, Game, Standing, TurnResult, average
from finn_gewinnt.domain.turn import MAX_DARTS

TON = 100
HIGH_TON = 140
MAXIMUM = 180
MAX_DOUBLE_REST = 40


@dataclass(frozen=True)
class PlayerStatistics:
    name: str
    average: float
    leg_averages: tuple[float, ...]
    highest_turn: int
    tons: int  # Aufnahmen von 100 bis 139
    high_tons: int  # 140 bis 179
    maximums: int  # 180
    highest_finish: int | None
    double_rate: float | None  # None ohne Dart auf ein Double und bei Single Out


def statistics(game: Game) -> tuple[PlayerStatistics, ...]:
    """In der Reihenfolge der Rangliste."""
    standing = game.standing()
    return tuple(
        _player(name, standing, name not in game.single_out) for name in _ranking(game, standing)
    )


def _ranking(game: Game, standing: Standing) -> list[str]:
    """Nach Legs und Rest, bei "bis alle fertig sind" nach den Finishes."""
    if game.play_on:
        order = {name: place for place, name in enumerate(standing.finishes)}
        return sorted(game.players, key=lambda name: order.get(name, len(order)))
    players = sorted(standing.players, key=lambda player: (-player.legs, player.rest))
    return [player.name for player in players]


def _player(name: str, standing: Standing, double_out: bool) -> PlayerStatistics:
    turns = [turn for turn in standing.turns if turn.player == name]
    points = [turn.points for turn in turns]
    finishes = [turn.rests[0] for turn in turns if turn.finish]
    doubles = _darts_at_double(turns) if double_out else 0
    legs = sorted({turn.leg for turn in turns})
    return PlayerStatistics(
        name,
        _average_of(turns),
        tuple(_average_of([turn for turn in turns if turn.leg == leg]) for leg in legs),
        max(points, default=0),
        sum(TON <= value < HIGH_TON for value in points),
        sum(HIGH_TON <= value < MAXIMUM for value in points),
        points.count(MAXIMUM),
        max(finishes, default=None),
        len(finishes) / doubles if doubles else None,
    )


def _average_of(turns: list[TurnResult]) -> float:
    return average(sum(turn.points for turn in turns), sum(turn.dart_count for turn in turns))


def _darts_at_double(turns: list[TurnResult]) -> int:
    """Fehlende Darts zählen als Fehlwürfe beim Rest nach der Aufnahme."""
    count = 0
    rests = {}  # je Leg
    for turn in turns:
        rest = rests.get(turn.leg, START_REST) - turn.points
        rests[turn.leg] = rest
        count += sum(map(_at_double, turn.rests))
        if not (turn.bust or turn.finish):
            count += (MAX_DARTS - len(turn.rests)) * _at_double(rest)
    return count


def _at_double(rest: int) -> bool:
    """Ein Dart bei diesem Rest kann das Leg beenden."""
    return rest == BULL_POINTS or (rest <= MAX_DOUBLE_REST and rest % 2 == 0)
