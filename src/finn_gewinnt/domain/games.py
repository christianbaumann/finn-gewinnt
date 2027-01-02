"""Verzeichnis der Spielarten: `type` in Speicher und API -> Klasse."""

from collections.abc import Iterable, Mapping
from typing import Any

from finn_gewinnt.domain.around_the_clock import AroundTheClock
from finn_gewinnt.domain.cricket import Cricket
from finn_gewinnt.domain.match import GameError, Match, OptionsError
from finn_gewinnt.domain.x01 import X01

GAMES: dict[str, type[Match]] = {
    X01.type: X01,
    Cricket.type: Cricket,
    AroundTheClock.type: AroundTheClock,
}
DEFAULT_TYPE = X01.type  # Dateien ohne `type`


class UnknownGameError(GameError):
    pass


def create(
    game_type: str, players: Iterable[str], legs_to_win: int, options: Mapping[str, Any]
) -> Match:
    if game_type not in GAMES:
        raise UnknownGameError(f'Die Spielart "{game_type}" gibt es nicht.')
    try:
        return GAMES[game_type].from_options(players, legs_to_win, options)
    except (TypeError, ValueError, LookupError, AttributeError) as error:
        raise OptionsError("Die Einstellungen passen nicht zur Spielart.") from error
