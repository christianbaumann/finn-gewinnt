"""Werte je Spieler über alle beendeten Spiele.

Jede Spielart rechnet ihre eigenen Werte, eingetragen in `VALUES`.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from finn_gewinnt.domain.games import GAMES
from finn_gewinnt.domain.match import Match
from finn_gewinnt.domain.statistics import darts_at_double
from finn_gewinnt.domain.x01 import X01, average

RECENT_GAMES = 30


@dataclass(frozen=True)
class Played:
    """Ein beendetes Spiel aus dem Speicher."""

    id: str
    date: datetime | None  # None, wenn der Dateiname keine Zeit ist
    game: Match


@dataclass(frozen=True)
class Entry:
    id: str
    date: datetime | None
    players: tuple[str, ...]
    winner: str | None


@dataclass(frozen=True)
class TypeHistory:
    type: str
    games: int
    wins: int  # wie `win_rate` nur aus Spielen ab 2 Spielern
    win_rate: float | None
    values: dict[str, Any]
    recent: tuple[Entry, ...]


def player_names(games: Sequence[Played]) -> list[str]:
    return sorted({name for played in games for name in played.game.players}, key=str.casefold)


def history(player: str, games: Sequence[Played]) -> tuple[TypeHistory, ...]:
    """Je gespielter Spielart, `games` kommt mit dem neuesten zuerst."""
    own = [played for played in games if player in played.game.players]
    by_type = {kind: [p for p in own if p.game.type == kind] for kind in GAMES}
    return tuple(_of_type(player, kind, found) for kind, found in by_type.items() if found)


def _of_type(player: str, kind: str, games: list[Played]) -> TypeHistory:
    winners = [played.game.standing().winner for played in games]
    rated = [w for played, w in zip(games, winners, strict=True) if len(played.game.players) > 1]
    wins = rated.count(player)
    values = VALUES.get(kind)
    return TypeHistory(
        kind,
        len(games),
        wins,
        wins / len(rated) if rated else None,
        values(player, [played.game for played in games]) if values else {},
        tuple(
            Entry(played.id, played.date, played.game.players, winner)
            for played, winner in zip(games[:RECENT_GAMES], winners, strict=False)
        ),
    )


def _x01_values(player: str, games: Sequence[X01]) -> dict[str, Any]:
    points = darts = doubles = checkouts = 0
    finishes = []
    for game in games:
        turns = [turn for turn in game.standing().turns if turn.player == player]
        points += sum(turn.points for turn in turns)
        darts += sum(turn.dart_count for turn in turns)
        finished = [turn.rests[0] for turn in turns if turn.finish]
        finishes += finished
        if player not in game.single_out:
            doubles += darts_at_double(turns)
            checkouts += len(finished)
    return {
        "average": average(points, darts),
        "highest_finish": max(finishes, default=None),
        "double_rate": checkouts / doubles if doubles else None,
    }


VALUES: dict[str, Callable[[str, Sequence[Any]], dict[str, Any]]] = {
    X01.type: _x01_values,
}
