"""Startet die Weboberfläche, nur lokal erreichbar."""

from pathlib import Path

import uvicorn

from finn_gewinnt.web.app import create_app
from finn_gewinnt.web.cameras import LiveCatalog, ReplayCatalog

HOST = "127.0.0.1"


def serve(port: int, data_dir: Path, replay: Path | None) -> None:
    catalog = ReplayCatalog(replay) if replay else LiveCatalog()
    print(f"http://{HOST}:{port}  (Ende mit Strg+C)")
    uvicorn.run(create_app(catalog, data_dir), host=HOST, port=port, log_level="warning")
