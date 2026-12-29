from dataclasses import dataclass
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
