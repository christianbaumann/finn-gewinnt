"""Startet die Weboberfläche, nur lokal erreichbar."""

from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import uvicorn
from fastapi import FastAPI

from finn_gewinnt import storage
from finn_gewinnt.cameras.source import CAMERA_COUNT, FrameSource
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.web.app import create_app
from finn_gewinnt.web.assign_app import create_assign_app
from finn_gewinnt.web.cameras import LiveCatalog, ReplayCatalog, SessionCatalog
from finn_gewinnt.web.live_app import create_live_app
from finn_gewinnt.web.mode_app import Switch
from finn_gewinnt.web.no_cameras_app import create_no_cameras_app
from finn_gewinnt.web.session import LiveSession

HOST = "127.0.0.1"


def _server(app, port: int) -> uvicorn.Server:
    print(f"http://{HOST}:{port}  (Ende mit Strg+C)")
    return uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="warning"))


def serve(port: int, data_dir: Path, replay: Path | None) -> None:
    catalog = ReplayCatalog(replay) if replay else LiveCatalog()
    _server(create_app(catalog, data_dir), port).run()


def _run_until_switch(
    port: int,
    create: Callable[[Callable[[Switch], None] | None], FastAPI],
    switching: bool = True,
) -> Switch | None:
    """Läuft bis zum Schalter oder Strg+C. Ohne `switching` gibt es keinen Schalter."""
    chosen: list[Switch] = []

    def switch(target: Switch) -> None:
        chosen.append(target)
        server.should_exit = True

    server = _server(create(switch if switching else None), port)
    server.run()
    return chosen[0] if chosen else None


def calibrate_first(port: int, data_dir: Path) -> Switch | None:
    """Erstkalibrierung: der Server endet nach "Speichern" (None) oder mit dem Schalter."""
    saved = False
    chosen: list[Switch] = []

    def done() -> None:
        nonlocal saved
        saved = True
        server.should_exit = True

    def switch(target: Switch) -> None:
        chosen.append(target)
        server.should_exit = True

    app = create_app(LiveCatalog(), data_dir, on_save=done, continues=True, switch=switch)
    server = _server(app, port)
    server.run()
    if chosen:
        return chosen[0]
    if not saved:
        raise KeyboardInterrupt
    return None


def report_no_cameras(port: int, problem: str, search: Callable[[], None]) -> Switch:
    chosen = _run_until_switch(port, lambda switch: create_no_cameras_app(problem, search, switch))
    if not chosen:
        raise KeyboardInterrupt
    return chosen


def serve_simulation(port: int, turns: Path, store: GameStorage) -> Switch | None:
    # Ohne Bildquelle gibt es keinen Thread zu starten
    session = LiveSession(None, {}, turns, {}, store=store)
    return _run_until_switch(port, lambda switch: create_live_app(session, switch=switch))


def choose_cameras(
    port: int, references: Mapping[str, np.ndarray], images: Mapping[str, np.ndarray]
) -> dict[str, str]:
    """Zuordnung von Hand im Browser: je kalibrierter Kamera der Schlüssel ihres Bilds."""
    chosen: dict[str, str] = {}

    def done(assignment: dict[str, str]) -> None:
        chosen.update(assignment)
        server.should_exit = True

    print("Kameras nicht eindeutig erkannt, bitte im Browser zuordnen.")
    server = _server(create_assign_app(references, images, done), port)
    server.run()
    if not chosen:
        raise KeyboardInterrupt
    return chosen


def create_session_app(
    session: LiveSession, data_dir: Path, switch: Callable[[Switch], None] | None = None
):
    """Live-Anzeige samt Neukalibrierung einer oder aller Kameras."""

    def reload() -> None:
        saved = storage.load_calibrations(data_dir)
        calibrations = {name: calibration for name, (_, calibration) in saved.items()}
        session.recalibrate(calibrations, storage.load_references(data_dir))

    calibration_app = create_app(
        SessionCatalog(session), data_dir, counts=(1, CAMERA_COUNT), on_save=reload
    )
    return create_live_app(session, calibration_app, switch)


def serve_live(
    port: int,
    source: FrameSource,
    calibrations: Mapping[str, Calibration],
    references: Mapping[str, np.ndarray],
    data_dir: Path,
    turns: Path,
    store: GameStorage,
    camera_ids: Mapping[str, str],
    switching: bool = False,
) -> Switch | None:
    session = LiveSession(source, calibrations, turns, camera_ids, references, store)
    session.start()
    try:
        return _run_until_switch(
            port, lambda switch: create_session_app(session, data_dir, switch), switching
        )
    finally:
        session.stop()
