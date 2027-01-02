"""Ansagen, die alle Spielarten teilen. Was eine Änderung sagt, legt `web/games/` fest.

Der Browser spielt nur ab.
"""

import uuid
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

from finn_gewinnt.domain.match import Standing

NEED_DELAY_MS = 2000  # Pause nach dem Wechsel
S = TypeVar("S", bound=Standing)
KEPT_CALLS = 10  # der Browser fragt oft genug ab, je Änderung entstehen höchstens 5


@dataclass(frozen=True)
class Call:
    name: str  # wie in tools/cut_calls.py
    delay_ms: int = 0
    pending: bool = False  # überholt, sobald sich am Spiel wieder etwas ändert
    lasting: bool = False  # gilt auch über Beginn und Ende eines Spiels hinaus

    @property
    def file(self) -> str:
        return f"{self.name}.mp3"


GAME_ON = Call("game-on")
NO_SCORE = Call("no_score")
YOU_REQUIRE = Call("du-brauchst", NEED_DELAY_MS, pending=True)


def finish_call(standing: Standing) -> Call:
    return Call("match" if standing.over else "game-shot")


def camera_call(camera: str, state: str) -> Call:
    """`state` ist "black" oder "back", aus "cam1" wird "camera-1-black"."""
    return Call(f"camera-{camera.removeprefix('cam')}-{state}", lasting=True)


def announce_change(
    old: S,
    new: S,
    turn_call: Callable[[S], Call | None],  # was zur laufenden Aufnahme zu sagen ist
    switch_calls: Callable[[S], tuple[Call, ...]],  # nach dem Werten einer Aufnahme
) -> tuple[Call, ...]:
    """Ansagen für den Weg von einem Stand desselben Spiels zum nächsten."""
    if len(new.turns) < len(old.turns):
        return ()  # zurückgeholt
    if len(new.turns) > len(old.turns):
        return switch_calls(new)
    spoken = turn_call(new)
    return (spoken,) if spoken and spoken != turn_call(old) else ()


class CallLog:
    """Die letzten Ansagen, fortlaufend nummeriert, damit keine doppelt läuft.

    Der Browser spielt nur, was noch in der Liste steht.
    """

    def __init__(self) -> None:
        self._calls: deque[tuple[int, Call]] = deque(maxlen=KEPT_CALLS)
        self._number = 0
        self._id = uuid.uuid4().hex  # nach einem Neustart zählt die Nummer wieder ab 1

    def add(self, *calls: Call) -> None:
        for call in calls:
            self._number += 1
            self._calls.append((self._number, call))

    def drop_pending(self) -> None:
        kept = [entry for entry in self._calls if not entry[1].pending]
        self._calls = deque(kept, maxlen=KEPT_CALLS)

    def clear(self, repeated: tuple[Call, ...] = ()) -> None:
        """Verwirft alles bis auf die dauerhaften Ansagen, die nicht gleich neu folgen."""
        kept = [(n, c) for n, c in self._calls if c.lasting and c not in repeated]
        self._calls = deque(kept, maxlen=KEPT_CALLS)

    def state(self) -> dict:
        return {
            "calls_id": self._id,
            "calls_last": self._number,
            "calls": [
                {"number": number, "file": call.file, "delay_ms": call.delay_ms}
                for number, call in self._calls
            ],
        }
