import json
from pathlib import Path

import numpy as np

from finn_gewinnt.cameras.source import Frame, FrameSet, RecordingError
from finn_gewinnt.image_file import read_image

META_FILE = "meta.json"


def _restore(image: np.ndarray, offset: list[int], size: list[int]) -> np.ndarray:
    """Setzt den Zuschnitt zurück an seine Stelle im Originalbild, der Rest ist schwarz."""
    (x, y), (width, height) = offset, size
    rows, cols = image.shape[:2]
    if x < 0 or y < 0 or x + cols > width or y + rows > height:
        raise RecordingError(f"Zuschnitt passt nicht ins Originalbild {width}x{height}.")
    full = np.zeros((height, width, *image.shape[2:]), image.dtype)
    full[y : y + rows, x : x + cols] = image
    return full


class ReplaySource:
    """FrameSource für gespeicherte Bilder <kamera>-<label>.png mit meta.json."""

    def __init__(self, folder: Path | str, label: str):
        self._folder = Path(folder)
        self._label = label
        meta_path = self._folder / META_FILE
        try:
            self._cameras = json.loads(meta_path.read_text(encoding="utf-8"))["cameras"]
        except (OSError, ValueError, KeyError) as error:
            raise RecordingError(f"{meta_path} fehlt oder ist unlesbar.") from error

    def read(self) -> FrameSet:
        return FrameSet(tuple(self._load(name) for name in sorted(self._cameras)))

    def _load(self, name: str) -> Frame:
        image = read_image(self._folder / f"{name}-{self._label}.png")
        crop = self._cameras[name]
        try:
            return Frame(name, _restore(image, crop["crop_offset"], crop["original_size"]), 0.0)
        except (KeyError, TypeError, ValueError) as error:
            raise RecordingError(f"{self._folder / META_FILE} ist unlesbar.") from error
