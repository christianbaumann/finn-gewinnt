"""Zustand, Ansagen und Ergebnis von Around the Clock."""

from finn_gewinnt.domain.around_the_clock import (
    BULL,
    AroundTheClock,
    Standing,
    statistics,
)
from finn_gewinnt.domain.turn import Dart
from finn_gewinnt.web.calls import YOU_REQUIRE, Call, announce_change, finish_call

_PREFIXES = {"double": "D", "triple": "T", "single": "", "inner": "innen ", "outer": "außen "}


def _label(field: str, target: int) -> str:
    return "Bull" if target == BULL else f"{_PREFIXES[field]}{target}"


def state(game: AroundTheClock, standing: Standing, darts: tuple[Dart, ...]) -> dict:
    return {
        "field": game.field,
        "mode": game.mode,
        "order": game.order,
        "random": game.random,
        "bull": game.bull,
        "finish": standing.finish,
        "players": [
            {
                "name": player.name,
                "legs": player.legs,
                "target": None if player.target is None else _label(game.field, player.target),
                "next": [_label(game.field, target) for target in player.upcoming],
                "open": player.open,
                "hits": player.hits,
                "darts": player.darts,
            }
            for player in standing.players
        ],
    }


def result(game: AroundTheClock) -> dict:
    return {
        "ranked": len(game.players) > 1,
        "players": [
            {
                "name": player.name,
                "legs": player.legs,
                "hits": player.hits,
                "darts": player.darts,
                "targets": [
                    {
                        "target": _label(game.field, entry.target),
                        "hits": entry.hits,
                        "darts": entry.darts,
                    }
                    for entry in player.targets
                ],
            }
            for player in statistics(game)
        ],
    }


def announce(old: Standing, new: Standing) -> tuple[Call, ...]:
    # Die Wahl beim Stechen wertet keine neue Aufnahme, entscheidet aber das Leg
    if old.tie and not new.tie and len(new.turns) == len(old.turns):
        return () if new.current else (finish_call(new), *_need(new))
    return announce_change(old, new, _turn_call, _switch_calls)


def _turn_call(standing: Standing) -> Call | None:
    return finish_call(standing) if standing.finish else None


def _switch_calls(standing: Standing) -> tuple[Call, ...]:
    won = (finish_call(standing),) if standing.turns[-1].decided else ()
    return (*won, *_need(standing))


def _need(standing: Standing) -> tuple[Call, ...]:
    """Ziel des Nächsten: "You require", Art des Felds, Zahl oder Bull."""
    if standing.over or standing.tie:
        return ()
    player = next(p for p in standing.players if p.name == standing.thrower)
    # "Single" sagt niemand, und bei den Single-Feldern zählt am Bull nur "25"
    spoken = standing.field != "single" and (player.target != BULL or standing.field == "double")
    kind = (standing.field,) if spoken else ()
    names = (*kind, "bull" if player.target == BULL else str(player.target))
    return (YOU_REQUIRE, *(Call(name, pending=True) for name in names))
