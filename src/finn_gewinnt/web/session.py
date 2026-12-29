"""Laufende Auswertung der Kameras für die Live-Anzeige."""

import logging
import threading
from collections.abc import Mapping

import cv2
import numpy as np

from finn_gewinnt.cameras.source import CameraError, FrameSource
from finn_gewinnt.domain.turn import MAX_DARTS, Dart, Turn
from finn_gewinnt.vision.calibration import Calibration, ImageLine
from finn_gewinnt.vision.scene import DartsPulled, NewDart, Scene

RETRY_S = 1.0
AXIS_COLOR = (0, 255, 0)
FAILURE = "Die Auswertung ist fehlgeschlagen, Details im Terminal."

log = logging.getLogger(__name__)


def _dart_state(dart: Dart) -> dict:
    score = dart.score
    return {
        "field": score.label if score else None,
        "points": score.points if score else None,
        "position": [dart.point.x, dart.point.y] if dart.point else None,
        "cameras": dart.cameras,
        "confidence": dart.confidence.value,
    }


class LiveSession:
    def __init__(self, source: FrameSource, calibrations: Mapping[str, Calibration]):
        self._source = source
        self._scene = Scene(calibrations)
        self.cameras = sorted(calibrations)
        self._turn = Turn()
        self._axes: list[Mapping[str, ImageLine]] = []
        self._images: dict[str, np.ndarray] = {}
        self._error: str | None = None
        self._lock = threading.Lock()
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def step(self) -> None:
        """Ein Bildsatz."""
        frames = self._source.read()
        with self._lock:
            event = self._scene.update(frames)
            self._images = {f.camera: f.image for f in frames.frames}
            self._error = None
            if isinstance(event, NewDart) and not self._turn.full:
                hit = event.hit
                dart = Dart(hit.point, hit.cameras, hit.confidence) if hit else Dart()
                self._turn = self._turn.add(dart)
                self._axes.append(event.axes)
            elif isinstance(event, DartsPulled):
                self._finish_turn()

    def next_turn(self) -> None:
        with self._lock:
            self._scene.next_turn()
            self._finish_turn()

    def _finish_turn(self) -> None:
        self._turn = self._turn.following()
        self._axes = []

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "turn": self._turn.number,
                "total": self._turn.total,
                "max_darts": MAX_DARTS,
                "darts": [_dart_state(d) for d in self._turn.darts],
                "phase": self._scene.phase.value,
                "error": self._error,
            }

    def image(self, name: str) -> np.ndarray | None:
        """Letztes Bild der Kamera mit den Dartachsen der Aufnahme."""
        with self._lock:
            if name not in self._images:
                return None
            image = self._images[name].copy()
            for axes in self._axes:
                if name in axes:
                    tail, tip = (tuple(map(round, point)) for point in axes[name])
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

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopped.set()
        self._thread.join()
