"""Laufende Auswertung der Kameras für die Live-Anzeige."""

import logging
import threading
import time
from collections import deque
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import CameraError, FrameSource, RecordingError
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.checkout import suggest_checkout
from finn_gewinnt.domain.game import Game
from finn_gewinnt.domain.statistics import statistics
from finn_gewinnt.domain.turn import (
    MAX_DARTS,
    Correction,
    Dart,
    Turn,
    TurnFullError,
)
from finn_gewinnt.game_storage import GameStorage, Status
from finn_gewinnt.vision.calibration import Calibration, ImageLine
from finn_gewinnt.vision.scene import DartsPulled, NewDart, Scene, Shot, Unrecognized, judge
from finn_gewinnt.web.calls import GAME_ON, CallLog, announce, camera_call
from finn_gewinnt.web.recognition import Job, RecognitionQueue

RETRY_S = 1.0
# So viele gewertete Aufnahmen behalten ihre Bilder für "Rückgängig", je etwa 40 MB
PAST_TURNS = 3
AXIS_COLOR = (0, 255, 0)
FAILURE = "Die Auswertung ist fehlgeschlagen, Details im Terminal."
COMPUTING = "rechnet"

log = logging.getLogger(__name__)


class TurnEndedError(Exception):
    pass


class NoGameError(Exception):
    pass


class UndoBlockedError(Exception):
    pass


class RecalledTurnError(Exception):
    pass


class SimulatedError(Exception):
    pass


def _label(dart: Dart) -> str:
    if dart.by_hand:
        return "von Hand"
    return "korrigiert" if dart.correction else dart.confidence.value


def _dart_state(dart: Dart) -> dict:
    score, point = dart.score, dart.position
    return {
        "field": score.label if score else None,
        "points": score.points if score else None,
        "position": [point.x, point.y] if point else None,
        "cameras": dart.cameras,
        "confidence": _label(dart),
    }


def _result_state(game: Game) -> dict:
    return {
        "ranked": len(game.players) > 1,  # allein gibt es keine Rangliste
        "players": [asdict(player) for player in statistics(game)],
    }


def _game_state(game: Game, darts: tuple[Dart, ...]) -> dict:
    """Spielstand mit der laufenden Aufnahme als Vorschau."""
    standing = game.standing(darts)
    way = None
    if not (standing.over or standing.bust or standing.finish):
        player = next(p for p in standing.players if p.name == standing.thrower)
        way = suggest_checkout(player.rest, MAX_DARTS - len(darts), player.double_out)
    return {
        "leg": standing.leg,
        "legs_to_win": game.legs_to_win,
        "play_on": game.play_on,
        "thrower": standing.thrower,
        "winner": standing.winner,
        "over": standing.over,
        # Erst nach dem Werten, eine Vorschau lässt sich noch korrigieren
        "result": _result_state(game) if standing.over and not standing.current else None,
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


@dataclass
class _Capture:
    shot: Shot | None = None
    axes: Mapping[str, ImageLine] = field(default_factory=dict)


@dataclass
class _Record:
    """Was zur laufenden Aufnahme neben den Darts gespeichert wird."""

    captures: list[_Capture] = field(default_factory=list)  # je Dart der Aufnahme
    removed: list[tuple[Dart, _Capture]] = field(default_factory=list)
    unrecognized: Shot | None = None  # gehört zum nächsten von Hand ergänzten Treffer
    folder: Path | None = None
    verified: bool = False
    recalled: bool = False  # aus dem Spiel zurückgeholt, nicht mehr bestätigbar
    lost: bool = False  # zurückgeholt, die Bilder fehlen
    untouched: bool = False  # zurückgeholt und noch unverändert


class LiveSession:
    def __init__(
        self,
        source: FrameSource | None,  # None: Simulation, Darts kommen nur von Hand
        calibrations: Mapping[str, Calibration],
        turns: Path,
        camera_ids: Mapping[str, str],
        references: Mapping[str, np.ndarray] | None = None,
        store: GameStorage | None = None,  # damit läuft das gespeicherte Spiel weiter
    ):
        self._source = source
        self._calibrations = dict(calibrations)
        self._camera_ids = dict(camera_ids)
        self._turns = turns
        self._scene = Scene(calibrations, references)
        self.simulated = source is None
        self.cameras = [] if self.simulated else sorted(calibrations)
        self._turn = Turn()
        self.store = store
        running = store.load_running_game() if store else None
        # Bestätigte Aufnahmen des Spiels: Nummer der Aufnahme im Spiel und ihr Ordner
        self._game_name, self._stored_game, self._confirmed = running or ("", None, {})
        self._storage_error: str | None = None
        self._calls = CallLog()
        # Als schwarz gemeldete Kameras, gilt auch nach einer Neukalibrierung weiter
        self._black: frozenset[str] = frozenset()
        self._record = _Record()
        self._past: deque[_Record] = deque(maxlen=PAST_TURNS)  # zuletzt gewertete zuletzt
        self._images: dict[str, np.ndarray] = {}
        self._error: str | None = None
        # Fehler der Erkennung und bis wann er gezeigt wird
        self._failure: tuple[str | None, float] = (None, 0.0)
        self._lock = threading.Lock()
        self._jobs = RecognitionQueue(self._lock, self._recognition_failed)
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    @property
    def _game(self) -> Game | None:
        return self._stored_game

    @_game.setter
    def _game(self, game: Game | None) -> None:
        """Jede Änderung am Spiel läuft hier durch und wird gespeichert."""
        previous, self._stored_game = self._stored_game, game
        if game:
            if not previous and self.store:
                self._game_name = self.store.new_game_name()
            self._keep(game, Status.FINISHED if game.standing().over else Status.RUNNING)
        elif previous and not previous.standing().over:
            self._keep(previous, Status.ABORTED)

    def _keep(self, game: Game, status: Status) -> None:
        if not self.store:
            return
        try:
            self.store.save_game(self._game_name, game, status, self._confirmed)
            self._storage_error = None
        except RecordingError as error:
            # Weiterspielen: die nächste Änderung schreibt das ganze Spiel. Nach "Beenden"
            # gibt es keine, dann bleibt die Datei auf "läuft" und ein Neustart setzt fort
            log.error("%s", error)
            self._storage_error = str(error)

    def step(self) -> None:
        """Ein Bildsatz."""
        frames = self._source.read()
        with self._lock:
            event = self._scene.update(frames)
            self._report_black()
            self._images = {f.camera: f.image for f in frames.frames}
            self._error = None
            if isinstance(event, Shot):
                self._jobs.put(self._recognition(event))
            elif isinstance(event, DartsPulled):
                self._jobs.put(self._pull(event))

    def _recognition(self, shot: Shot) -> Job:
        calibrations = self._calibrations
        return Job(
            compute=lambda: judge(shot, calibrations),
            apply=self._take,
            abandon=lambda: shot.occupancy.resolve(False),
        )

    def _take(self, event: NewDart | Unrecognized) -> None:
        """Ergebnis eines Shots. Ist die Aufnahme schon voll, zählt der Dart nicht."""
        found = isinstance(event, NewDart)
        event.shot.occupancy.resolve(found)
        if not found:
            self._record.unrecognized = event.shot
        elif not self._turn.full:
            with self._announcing():
                hit = event.hit
                dart = Dart(hit.point, hit.cameras, hit.confidence) if hit else Dart()
                self._add(dart, _Capture(event.shot, event.axes))
                self._changed()

    def _pull(self, event: DartsPulled) -> Job:
        def apply(_: None) -> None:
            if event.occupancy.dart:
                with self._announcing():
                    self._finish_turn()

        return Job(apply)

    def recalibrate(
        self,
        calibrations: Mapping[str, Calibration],
        references: Mapping[str, np.ndarray],
    ) -> None:
        """Neue Kalibrierung: beginnt mit leerer Scheibe eine neue Aufnahme."""
        with self._lock, self._announcing():
            self._jobs.discard()
            self._calibrations = dict(calibrations)
            self._scene = Scene(calibrations, references)
            self._finish_turn()
            # Alte Bilder passen nicht zur neuen Kalibrierung
            self._past.clear()

    def frames(self) -> list[tuple[str, str, np.ndarray | None]]:
        """Je Kamera Name, unique ID und letztes Bild."""
        with self._lock:
            return [(n, self._camera_ids[n], self._images.get(n)) for n in self.cameras]

    def next_turn(self) -> None:
        """Wartet, ohne das Lock zu halten, bis alle Darts davor gerechnet sind."""
        with self._lock:
            # Schon jetzt: was nach dem Klick trifft, gehört zur nächsten Aufnahme
            self._scene.next_turn()
            turn = self._turn.number

            def apply(_: None) -> None:
                # Hat das Ziehen davor die Aufnahme beendet, gilt der Klick nicht der nächsten
                if turn == self._turn.number:
                    with self._announcing():
                        self._finish_turn(count_empty=True)

            if not self._jobs.pending:
                apply(None)
                return
            job = Job(apply)
            self._jobs.put(job)
        job.done.wait()

    def start_game(self, game: Game) -> None:
        """Beginnt mit leerer Aufnahme, was schon steckt, zählt nicht."""
        with self._lock:
            self._jobs.discard()
            self._game = None
            self._scene.next_turn()
            self._finish_turn()
            self._confirmed.clear()
            self._past.clear()
            self._game = game
            black = tuple(camera_call(n, "black") for n in sorted(self._black))
            self._calls.clear(repeated=black)
            self._calls.add(GAME_ON, *black)

    def end_game(self) -> None:
        with self._lock:
            self._game = None
            self._calls.clear()

    def undo(self) -> None:
        """Holt die vorige Aufnahme mit ihren Darts zurück, unter einer neuen Nummer."""
        with self._lock, self._announcing():
            if not self._game:
                raise NoGameError("Es läuft kein Spiel.")
            if self._undo_blocked():
                raise UndoBlockedError(
                    "Die laufende Aufnahme enthält Darts, sie gingen verloren. "
                    "Erst werten oder löschen."
                )
            # Die zurückgeholte Aufnahme fällt weg, was neu eingegeben wird, kann abweichen
            if self._record.recalled and self._record.verified:
                storage.revoke_turn(self._record.folder)
            game, darts = self._game.undo()
            folder = self._confirmed.pop(len(game.turns), None)
            self._game = game  # speichert, daher erst nach dem Austragen
            self._turn = Turn(self._turn.number + 1, darts)
            past = self._past.pop() if self._past else None
            # Bei einer leeren, nie bestätigten Aufnahme fehlen keine Bilder
            recalled = bool(darts) or folder is not None
            record = past or _Record([_Capture() for _ in darts], lost=recalled)
            record.folder = folder or record.folder
            record.verified = folder is not None
            record.recalled = recalled
            record.untouched = True
            self._record = record

    def add(self, turn: int, point: BoardPoint | None) -> None:
        """Treffer von Hand ergänzen, ohne Punkt ein Abpraller."""
        with self._lock, self._announcing():
            self._check(turn)
            if self._turn.full:
                raise TurnFullError(f"Mehr als {MAX_DARTS} Darts gibt es nicht.")
            capture = _Capture()
            # Ein Abpraller hinterlässt nichts im Bild
            if point:
                capture.shot, self._record.unrecognized = self._record.unrecognized, None
                if capture.shot:
                    capture.shot.occupancy.dart = True
            self._add(Dart(correction=Correction(point), by_hand=True), capture)
            self._changed()

    def correct(self, turn: int, index: int, point: BoardPoint | None) -> None:
        with self._lock, self._announcing():
            self._check(turn)
            self._turn = self._turn.correct(index, Correction(point))
            self._changed()

    def remove(self, turn: int, index: int) -> None:
        with self._lock, self._announcing():
            self._check(turn)
            remaining = self._turn.remove(index)
            dart, capture = self._turn.darts[index], self._record.captures.pop(index)
            # Ein versehentlich ergänzter Treffer ist kein Fehler der Erkennung
            if not dart.by_hand:
                self._record.removed.append((dart, capture))
            elif capture.shot:
                self._record.unrecognized = capture.shot
            self._turn = remaining
            self._changed()

    def confirm(self, turn: int) -> None:
        """Speichert die Aufnahme als geprüft."""
        with self._lock:
            self._check(turn)
            if self.simulated:
                raise SimulatedError("In der Simulation gibt es nichts zu bestätigen.")
            if self._record.recalled:
                raise RecalledTurnError("Zurückgeholte Aufnahmen lassen sich nicht bestätigen.")
            self._save(verified=True)

    @contextmanager
    def _announcing(self) -> Iterator[None]:
        """Sagt an, was die Änderung am laufenden Spiel bewirkt."""
        game, darts = self._game, self._turn.darts
        try:
            yield
        finally:
            # Auch bei einem Fehler: die Änderung kann schon erfolgt sein
            if self._game and (self._game, self._turn.darts) != (game, darts):
                self._calls.drop_pending()
                old = game.standing(darts)
                self._calls.add(*announce(old, self._game.standing(self._turn.darts)))

    def _report_black(self) -> None:
        """Sagt Ausfall und Rückkehr einer Kamera an und schreibt sie ins Log."""
        black, self._black = self._black, self._scene.black
        for name in sorted(black ^ self._black):
            failed = name in self._black
            message = "liefert nur schwarze Bilder" if failed else "liefert wieder ein Bild"
            log.warning("%s (%s) %s", name, self._camera_ids[name], message)
            self._calls.add(camera_call(name, "black" if failed else "back"))

    def _check(self, turn: int) -> None:
        if turn != self._turn.number:
            raise TurnEndedError(f"Aufnahme {turn} ist bereits beendet.")

    def _add(self, dart: Dart, capture: _Capture) -> None:
        self._turn = self._turn.add(dart)
        self._record.captures.append(capture)

    def _undo_blocked(self) -> bool:
        """Neu eingegebene oder noch nicht gerechnete Darts gingen unbemerkt verloren."""
        return self._jobs.pending or (bool(self._turn.darts) and not self._record.untouched)

    def _changed(self) -> None:
        """Speichert korrigierte Aufnahmen mit Bildern, geändert gelten sie nicht als geprüft."""
        record = self._record
        record.untouched = False
        if self.simulated:
            return
        if record.lost and record.folder:
            # Der Ordner hat Bilder, die hier fehlen: nur den Vermerk ändern, nie überschreiben.
            # Scheitert er, folgt er bei der nächsten Änderung
            if record.verified:
                storage.revoke_turn(record.folder)
                record.verified = False
            record.folder = None
        corrected = record.removed or any(dart.correction for dart in self._turn.darts)
        # Ein vorhandener Ordner bleibt aktuell, auch wenn die Korrektur wieder gelöscht ist
        if record.folder or corrected:
            # Auch wenn das Speichern scheitert: erneutes Bestätigen bleibt möglich
            record.verified = False
            self._save(verified=False)

    def _save(self, verified: bool) -> None:
        if self._record.folder is None:
            name = f"{datetime.now():%Y%m%d-%H%M%S}-{self._turn.number:03}"
            self._record.folder = self._turns / name
        darts = [
            (dart, capture.shot, False)
            for dart, capture in zip(self._turn.darts, self._record.captures, strict=True)
        ]
        darts += [(dart, capture.shot, True) for dart, capture in self._record.removed]
        storage.save_turn(
            self._record.folder, darts, self._camera_ids, self._calibrations, verified
        )
        self._record.verified = verified

    def _finish_turn(self, count_empty: bool = False) -> None:
        """Im Spiel wird die Aufnahme gewertet, eine leere nur mit `count_empty`."""
        following = self._turn.following()
        if self._game and (self._turn.darts or count_empty) and not self._game.standing().over:
            if self._record.verified:
                self._confirmed[len(self._game.turns)] = self._record.folder
            self._game = self._game.finish_turn(self._turn.darts)
            self._past.append(self._record)
            # Auch nach einer leeren Aufnahme: späte Klicks träfen sonst den Nächsten
            following = Turn(self._turn.number + 1)
        self._turn = following
        self._record = _Record()

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "turn": self._turn.number,
                "total": self._turn.total,
                "max_darts": MAX_DARTS,
                "darts": [_dart_state(d) for d in self._turn.darts],
                "simulated": self.simulated,
                "confirmable": not self.simulated
                and not self._record.recalled
                and bool(self._turn.darts or self._record.removed),
                "verified": self._record.verified,
                "phase": COMPUTING if self._jobs.pending else self._scene.phase.value,
                "error": self._error or self._recent_failure(),
                "moved": sorted(self._scene.moved),
                "black": sorted(self._scene.black),
                "storage_error": self._storage_error,
                "game": self._game
                and {
                    **_game_state(self._game, self._turn.darts),
                    "undoable": bool(self._game.turns) and not self._undo_blocked(),
                },
                **self._calls.state(),
            }

    def image(self, name: str) -> np.ndarray | None:
        """Letztes Bild der Kamera mit den Dartachsen der Aufnahme."""
        with self._lock:
            if name not in self._images:
                return None
            image = self._images[name].copy()
            for capture in self._record.captures:
                if name in capture.axes:
                    tail, tip = (tuple(map(round, point)) for point in capture.axes[name])
                    cv2.line(image, tail, tip, AXIS_COLOR, 2)
            return image

    def _run(self) -> None:
        while not self._stopped.is_set():
            try:
                self.step()
            except CameraError as error:
                self._fail(str(error))
            except Exception:
                log.exception("Auswertung fehlgeschlagen")
                self._fail(FAILURE)

    def _fail(self, message: str) -> None:
        with self._lock:
            self._error = message
        self._stopped.wait(RETRY_S)

    def _recognition_failed(self, error: Exception) -> None:
        if isinstance(error, CameraError):
            message = str(error)
        else:
            log.error("Auswertung fehlgeschlagen", exc_info=error)
            message = FAILURE
        self._failure = (message, time.monotonic() + RETRY_S)

    def _recent_failure(self) -> str | None:
        message, until = self._failure
        return message if time.monotonic() < until else None

    def start(self) -> None:
        if not self.simulated:
            self._jobs.start()
            self._thread.start()

    def stop(self) -> None:
        self._stopped.set()
        if not self.simulated:
            self._thread.join()
        self._jobs.stop()
