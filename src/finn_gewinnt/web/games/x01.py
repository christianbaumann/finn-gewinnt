"""Zustand, Ansagen und Ergebnis von 501."""

from dataclasses import asdict

from finn_gewinnt.domain.checkout import suggest_checkout
from finn_gewinnt.domain.statistics import statistics
from finn_gewinnt.domain.turn import MAX_DARTS, Dart
from finn_gewinnt.domain.x01 import X01, Standing
from finn_gewinnt.web.calls import (
    NO_SCORE,
    YOU_REQUIRE,
    Call,
    announce_change,
    finish_call,
)


def state(game: X01, standing: Standing, darts: tuple[Dart, ...]) -> dict:
    way = None
    if not (standing.over or standing.bust or standing.finish):
        player = next(p for p in standing.players if p.name == standing.thrower)
        way = suggest_checkout(player.rest, MAX_DARTS - len(darts), player.double_out)
    return {
        "play_on": game.play_on,
        "bust": standing.bust,
        "finish": standing.finish,
        "checkout": [score.label for score in way] if way else None,
        "lead": None if standing.over else standing.lead,
        "players": [
            {
                "name": player.name,
                "rest": player.rest,
                "legs": player.legs,
                "average": player.average_game,
                "last_turn": player.last_turn,
                "double_out": player.double_out,
            }
            for player in standing.players
        ],
    }


def result(game: X01) -> dict:
    return {
        "ranked": len(game.players) > 1,  # allein gibt es keine Rangliste
        "players": [asdict(player) for player in statistics(game)],
    }


def announce(old: Standing, new: Standing) -> tuple[Call, ...]:
    return announce_change(old, new, _turn_call, _need)


def _turn_call(standing: Standing) -> Call | None:
    """Was zur laufenden Aufnahme zu sagen ist."""
    turn = standing.current
    if not turn:
        return None
    if turn.bust:
        return NO_SCORE
    if turn.finish:
        return finish_call(standing)
    if len(turn.darts) < MAX_DARTS:
        return None
    return Call(str(turn.points)) if turn.points else NO_SCORE


def _need(standing: Standing) -> tuple[Call, ...]:
    """Rest des Nächsten, nur wenn er mit einer Aufnahme zu beenden ist."""
    if standing.over:
        return ()
    player = next(p for p in standing.players if p.name == standing.thrower)
    rest = player.rest
    if not suggest_checkout(rest, double_out=player.double_out):
        return ()
    return (YOU_REQUIRE, Call(str(rest), pending=True))
