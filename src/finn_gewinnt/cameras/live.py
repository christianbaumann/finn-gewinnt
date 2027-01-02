import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass

import cv2
import numpy as np

from finn_gewinnt.cameras.source import (
    CAMERA_COUNT,
    CameraAccessError,
    CameraMissingError,
    CameraReadError,
    Frame,
    FrameSet,
)

FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FRAME_RATE = 30
READ_TIMEOUT_S = 2.0
# Anlauf dauert länger, auch bei nur 10 fps
WARMUP_TIMEOUT_S = 10.0
# Die ersten Bilder sind noch nicht belichtet
WARMUP_FRAMES = 15
RETRY_DELAY_S = 0.01

ACCESS_HINTS = {
    "darwin": "macOS: unter Systemeinstellungen > Datenschutz & Sicherheit > Kamera "
    "das Terminal freigeben und es neu starten.",
    "win32": "Windows: unter Einstellungen > Datenschutz und Sicherheit > Kamera "
    "den Kamerazugriff und den Zugriff für Desktop-Apps erlauben.",
}
ACCESS_HINT = ACCESS_HINTS.get(sys.platform, "Kamerafreigabe des Betriebssystems prüfen.")

# Auflisten und Öffnen brauchen dieselbe Schnittstelle, sonst passt der Index nicht.
# Windows: CAP_ANY listet jede Kamera doppelt, MSMF fehlt in opencv-python-headless
BACKENDS = {"darwin": cv2.CAP_AVFOUNDATION, "win32": cv2.CAP_DSHOW}


@dataclass(frozen=True)
class CameraInfo:
    index: int
    name: str
    unique_id: str
    is_usb: bool


def _backend() -> int:
    return BACKENDS.get(sys.platform, cv2.CAP_ANY)


def list_cameras() -> list[CameraInfo]:
    from cv2_enumerate_cameras import enumerate_cameras

    return [
        CameraInfo(c.index, c.name, c.path, c.vid is not None)
        for c in enumerate_cameras(_backend())
    ]


def suggest_cameras(cameras: Sequence[CameraInfo]) -> list[CameraInfo]:
    """Die USB-Kameras nach ID sortiert, unter Windows nur die gleichnamigen.

    Dort zählt auch die eingebaute Kamera eines Laptops als USB-Kamera. Sie darf eine
    fehlende Kamera nicht unbemerkt ersetzen.
    """
    usb = sorted((c for c in cameras if c.is_usb), key=lambda c: c.unique_id)
    if sys.platform == "win32" and len(usb) >= CAMERA_COUNT:
        name, count = Counter(c.name for c in usb).most_common(1)[0]
        if count > 1:
            return [c for c in usb if c.name == name]
    return usb


def select_cameras(
    cameras: Sequence[CameraInfo], unique_ids: Sequence[str] | None = None
) -> list[CameraInfo]:
    """Kameras zu den unique IDs, ohne Vorgabe die aus `suggest_cameras`.

    Der Index gilt nur bis zum nächsten Umstecken und wird daher nie vorgegeben.
    """
    if unique_ids is None:
        usb = suggest_cameras(cameras)
        if len(usb) != CAMERA_COUNT:
            raise CameraMissingError(
                f"{len(usb)} USB-Kameras gefunden, {CAMERA_COUNT} erwartet. "
                "USB-Verbindung prüfen oder mit --cameras wählen (siehe 'finn-gewinnt cameras')."
            )
        return usb
    if len(set(unique_ids)) != CAMERA_COUNT:
        raise CameraMissingError(f"Es braucht {CAMERA_COUNT} verschiedene Kameras.")
    return [find_camera(cameras, unique_id) for unique_id in unique_ids]


def find_camera(cameras: Sequence[CameraInfo], unique_id: str) -> CameraInfo:
    for camera in cameras:
        if camera.unique_id == unique_id:
            return camera
    raise CameraMissingError(f"Keine Kamera mit der ID {unique_id}. Siehe 'finn-gewinnt cameras'.")


def open_capture(index: int) -> cv2.VideoCapture:
    capture = cv2.VideoCapture(index, _backend())
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    capture.set(cv2.CAP_PROP_FPS, FRAME_RATE)
    if sys.platform == "win32":
        # Unkomprimiert reicht USB nicht für 3 Kameras. Erst nach der Größe setzen,
        # die stellt das Format sonst zurück
        capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc(*"MJPG"))
    return capture


def _check_size(frame: Frame) -> None:
    height, width = frame.image.shape[:2]
    if (width, height) != (FRAME_WIDTH, FRAME_HEIGHT):
        raise CameraAccessError(
            f"{frame.camera} liefert {width}x{height} statt {FRAME_WIDTH}x{FRAME_HEIGHT}."
        )


class _Reader(threading.Thread):
    """Liest eine Kamera fortlaufend und hält nur das neueste Bild."""

    def __init__(self, name: str, capture: cv2.VideoCapture):
        super().__init__(daemon=True)
        self.camera = name
        self.capture = capture
        self.latest: Frame | None = None
        self.count = 0
        self.failures = 0
        self.history: list[float] | None = None
        self.condition = threading.Condition()
        self.stopped = threading.Event()

    def run(self) -> None:
        try:
            while not self.stopped.is_set():
                self._grab()
        finally:
            self.capture.release()

    def _grab(self) -> None:
        try:
            ok, image = self.capture.read()
        except cv2.error:
            ok, image = False, None
        now = time.monotonic()
        if not ok:
            self.failures += 1
            time.sleep(RETRY_DELAY_S)
            return
        with self.condition:
            self.latest = Frame(self.camera, image, now)
            self.count += 1
            if self.history is not None:
                self.history.append(now)
            self.condition.notify_all()

    def wait_for(self, count: int, timeout: float) -> Frame:
        with self.condition:
            if not self.condition.wait_for(lambda: self.count >= count, timeout):
                raise CameraReadError(f"{self.camera} liefert keine Bilder mehr. {ACCESS_HINT}")
            return self.latest


def _black_frame(camera: str) -> Frame:
    image = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), np.uint8)
    return Frame(camera, image, time.monotonic())


class LiveCameras:
    """FrameSource für die angeschlossenen Kameras, benannt cam1 bis cam3."""

    def __init__(
        self,
        indices: Sequence[int],
        capture_factory: Callable[[int], cv2.VideoCapture] = open_capture,
    ):
        captures = []
        for index in indices:
            capture = capture_factory(index)
            if not capture.isOpened():
                for opened in captures:
                    opened.release()
                capture.release()
                raise CameraAccessError(
                    f"Kamera {index} lässt sich nicht öffnen. Belegt sie ein anderes Programm? "
                    f"{ACCESS_HINT}"
                )
            captures.append(capture)
        self._survives_loss = False
        self._readers = [_Reader(f"cam{n}", c) for n, c in enumerate(captures, start=1)]
        for reader in self._readers:
            reader.start()
        try:
            for reader in self._readers:
                _check_size(reader.wait_for(WARMUP_FRAMES, WARMUP_TIMEOUT_S))
        except BaseException:
            self.close()
            raise

    def survive_loss(self) -> None:
        """Ab jetzt liefert eine ausgefallene Kamera Schwarzbilder statt CameraReadError."""
        self._survives_loss = True

    def read(self) -> FrameSet:
        """Von jeder Kamera das nächste Bild nach dem Aufruf."""
        targets = [r.count + 1 for r in self._readers]
        frames = [self._next(r, t) for r, t in zip(self._readers, targets, strict=True)]
        if not any(frames):
            # Ohne Kamera, die den Takt vorgibt, liefe die Auswertung ungebremst
            time.sleep(1 / FRAME_RATE)
        return FrameSet(
            tuple(f or _black_frame(r.camera) for r, f in zip(self._readers, frames, strict=True))
        )

    def _next(self, reader: _Reader, count: int) -> Frame | None:
        """None, wenn die Kamera ausgefallen ist und das überlebt werden soll."""
        if not self._survives_loss:
            return reader.wait_for(count, READ_TIMEOUT_S)
        # Die Frist zählt ab dem letzten Bild: eine ausgefallene Kamera bremst nicht weiter
        with suppress(CameraReadError):
            return reader.wait_for(
                count, reader.latest.timestamp + READ_TIMEOUT_S - time.monotonic()
            )
        return None

    def record(self, seconds: float) -> tuple[float, dict[str, tuple[list[float], int]]]:
        """Startzeit, dazu Zeitstempel und Lesefehler je Kamera über die Messdauer."""
        failures_before = [r.failures for r in self._readers]
        for reader in self._readers:
            with reader.condition:
                reader.history = []
        start = time.monotonic()
        time.sleep(seconds)
        end = start + seconds
        result = {}
        for reader, before in zip(self._readers, failures_before, strict=True):
            with reader.condition:
                times = [t for t in reader.history if start <= t <= end]
                result[reader.camera] = (times, reader.failures - before)
                reader.history = None
        return start, result

    def close(self) -> None:
        for reader in self._readers:
            reader.stopped.set()
        for reader in self._readers:
            reader.join(READ_TIMEOUT_S)

    def __enter__(self) -> "LiveCameras":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
