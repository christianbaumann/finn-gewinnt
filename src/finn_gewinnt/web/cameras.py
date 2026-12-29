"""Kameraauswahl für die Weboberfläche: angeschlossene Kameras oder Wiedergabe."""

import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from finn_gewinnt.cameras import live
from finn_gewinnt.cameras.replay import ReplaySource
from finn_gewinnt.cameras.source import CameraMissingError, CameraReadError, Frame
from finn_gewinnt.web.session import LiveSession


class CameraCatalog(Protocol):
    def cameras(self) -> list[live.CameraInfo]: ...

    def capture(self, unique_ids: Sequence[str]) -> list[Frame]:
        """Je ID ein Bild, benannt cam1 ff. in der Reihenfolge der IDs."""
        ...


class LiveCatalog:
    def __init__(self):
        # Eine Kamera lässt sich nicht zweimal gleichzeitig öffnen
        self._lock = threading.Lock()

    def cameras(self) -> list[live.CameraInfo]:
        return sorted(live.list_cameras(), key=lambda c: c.unique_id)

    def capture(self, unique_ids: Sequence[str]) -> list[Frame]:
        with self._lock:
            found = live.list_cameras()
            indices = [live.find_camera(found, i).index for i in unique_ids]
            with live.LiveCameras(indices) as cameras:
                return list(cameras.read().frames)


class ReplayCatalog:
    def __init__(self, folder: Path, label: str = "empty"):
        self._frames = {f"replay-{f.camera}": f for f in ReplaySource(folder, label).read().frames}

    def cameras(self) -> list[live.CameraInfo]:
        return [
            live.CameraInfo(n, unique_id.removeprefix("replay-"), unique_id, True)
            for n, unique_id in enumerate(self._frames)
        ]

    def capture(self, unique_ids: Sequence[str]) -> list[Frame]:
        missing = [i for i in unique_ids if i not in self._frames]
        if missing:
            raise CameraMissingError(f"Keine Kamera mit der ID {', '.join(missing)}.")
        return [
            Frame(f"cam{n}", self._frames[i].image, 0.0) for n, i in enumerate(unique_ids, start=1)
        ]


class SessionCatalog:
    """Die Kameras der laufenden Live-Anzeige, zum Neukalibrieren. Namen wie dort."""

    def __init__(self, session: LiveSession):
        self._session = session

    def cameras(self) -> list[live.CameraInfo]:
        return [
            live.CameraInfo(n, name, unique_id, True)
            for n, (name, unique_id, _) in enumerate(self._session.frames())
        ]

    def capture(self, unique_ids: Sequence[str]) -> list[Frame]:
        found = {unique_id: (name, image) for name, unique_id, image in self._session.frames()}
        frames = []
        for unique_id in unique_ids:
            name, image = found.get(unique_id, (None, None))
            if image is None:
                raise CameraReadError(f"Noch kein Bild der Kamera mit der ID {unique_id}.")
            frames.append(Frame(name, image, 0.0))
        return frames
