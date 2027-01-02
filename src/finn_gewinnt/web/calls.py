"""Ansagen: welche Änderung am Spielstand was sagt. Der Browser spielt nur ab."""

import uuid
from collections import deque
from dataclasses import dataclass

from finn_gewinnt.domain.checkout import suggest_checkout
from finn_gewinnt.domain.game import Standing
from finn_gewinnt.domain.turn import MAX_DARTS

NEED_DELAY_MS = 2000  # Pause nach dem Wechsel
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


def camera_call(camera: str, state: str) -> Call:
    """`state` ist "black" oder "back", aus "cam1" wird "camera-1-black"."""
    return Call(f"camera-{camera.removeprefix('cam')}-{state}", lasting=True)


def announce(old: Standing, new: Standing) -> tuple[Call, ...]:
    """Ansagen für den Weg von einem Stand desselben Spiels zum nächsten."""
    if len(new.turns) < len(old.turns):
        return ()  # zurückgeholt
    if len(new.turns) > len(old.turns):
        return _need(new)
    spoken = _turn_call(new)
    return (spoken,) if spoken and spoken != _turn_call(old) else ()


def _turn_call(standing: Standing) -> Call | None:
    """Was zur laufenden Aufnahme zu sagen ist."""
    turn = standing.current
    if not turn:
        return None
    if turn.bust:
        return NO_SCORE
    if turn.finish:
        return Call("match" if standing.over else "game-shot")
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
    return (
        Call("du-brauchst", NEED_DELAY_MS, pending=True),
        Call(str(rest), pending=True),
    )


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
