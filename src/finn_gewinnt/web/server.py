"""Startet die Weboberfläche, nur lokal erreichbar."""

from collections.abc import Mapping
from pathlib import Path

import uvicorn

from finn_gewinnt.cameras.source import FrameSource
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.web.app import create_app
from finn_gewinnt.web.cameras import LiveCatalog, ReplayCatalog
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.session import LiveSession

HOST = "127.0.0.1"


def _run(app, port: int) -> None:
    print(f"http://{HOST}:{port}  (Ende mit Strg+C)")
    uvicorn.run(app, host=HOST, port=port, log_level="warning")


def serve(port: int, data_dir: Path, replay: Path | None) -> None:
    catalog = ReplayCatalog(replay) if replay else LiveCatalog()
    _run(create_app(catalog, data_dir), port)


def serve_live(
    port: int,
    source: FrameSource,
    calibrations: Mapping[str, Calibration],
    turns: Path,
    camera_ids: Mapping[str, str],
) -> None:
    session = LiveSession(source, calibrations, turns, camera_ids)
    session.start()
    try:
        _run(create_live_app(session), port)
    finally:
        session.stop()
