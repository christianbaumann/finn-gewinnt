"""Bilder lesen und schreiben, auch unter Pfaden mit Umlauten.

`cv2.imread` und `cv2.imwrite` scheitern unter Windows an solchen Pfaden.
"""

from pathlib import Path

import cv2
import numpy as np

from finn_gewinnt.cameras.source import RecordingError


def read_image(path: Path) -> np.ndarray:
    try:
        image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    except (OSError, cv2.error):
        image = None
    if image is None:
        raise RecordingError(f"Bild {path} fehlt oder ist unlesbar.")
    return image


def write_image(path: Path, image: np.ndarray) -> None:
    """Das Format folgt aus der Endung."""
    try:
        path.write_bytes(cv2.imencode(path.suffix, image)[1].tobytes())
    except (OSError, cv2.error) as error:
        raise RecordingError(f"{path} lässt sich nicht schreiben.") from error
