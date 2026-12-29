from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Protocol

import numpy as np

CAMERA_COUNT = 3


@dataclass(frozen=True)
class Frame:
    camera: str
    image: np.ndarray
    timestamp: float  # monotone Sekunden


@dataclass(frozen=True)
class FrameSet:
    frames: tuple[Frame, ...]


class FrameSource(Protocol):
    def read(self) -> FrameSet: ...


class Renamed:
    """FrameSource mit neuen Kameranamen, etwa nach der Zuordnung beim Start."""

    def __init__(self, source: FrameSource, names: Mapping[str, str]):
        self._source, self._names = source, dict(names)

    def read(self) -> FrameSet:
        return FrameSet(
            tuple(
                replace(frame, camera=self._names[frame.camera])
                for frame in self._source.read().frames
            )
        )


class CameraError(Exception):
    """Basis aller Fehler, die der Nutzer beheben kann."""


class CameraMissingError(CameraError):
    pass


class CameraAccessError(CameraError):
    pass


class CameraReadError(CameraError):
    pass


class RecordingError(CameraError):
    pass
