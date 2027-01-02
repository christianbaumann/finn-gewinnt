"""Anzeige und Ansagen je Spielart, ein Modul mit dem Namen des `type`.

Jedes Modul stellt bereit:

- `state(game, standing, darts)`: Felder der Spielart in `game` von `/api/state`,
  darunter `players` mit je einem `name`
- `announce(old, new)`: Ansagen zwischen zwei Ständen
- `result(game)`: Ergebnis nach dem Spiel
"""

from importlib import import_module
from types import ModuleType

from finn_gewinnt.domain.match import Match


def view_of(game: Match) -> ModuleType:
    return import_module(f"{__name__}.{game.type}")
