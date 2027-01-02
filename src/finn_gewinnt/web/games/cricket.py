"""Zustand, Ansagen und Ergebnis von Cricket."""

from dataclasses import asdict

from finn_gewinnt.domain.cricket import Cricket, Standing
from finn_gewinnt.domain.turn import MAX_DARTS, Dart
from finn_gewinnt.web.calls import Call, announce_change, finish_call


def state(game: Cricket, standing: Standing, darts: tuple[Dart, ...]) -> dict:
    return {
        "variant": game.variant,
        "scoring": game.scoring,
        "targets": list(game.targets),
        "leg_winner": standing.leg_winner,
        "players": [asdict(player) for player in standing.players],
    }


def result(game: Cricket) -> dict:
    return {
        "ranked": len(game.players) > 1,  # allein gibt es keine Rangliste
        "players": [asdict(player) for player in game.statistics()],
    }


def announce(old: Standing, new: Standing) -> tuple[Call, ...]:
    return announce_change(old, new, _turn_call, lambda standing: ())


def _turn_call(standing: Standing) -> Call | None:
    """Sieg sofort, die Marks erst nach dem 3. Dart."""
    turn = standing.current
    if not turn:
        return None
    if standing.leg_winner:
        return finish_call(standing)
    if len(turn.darts) < MAX_DARTS:
        return None
    return Call(f"marks-{turn.marks}" if turn.marks else "no-marks")
