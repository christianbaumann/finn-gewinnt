"""Welcher Schritt unter der Adresse läuft und der Schalter zwischen den Betriebsarten."""

from collections.abc import Callable
from enum import StrEnum
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

# Kennt den Server wieder: derselbe Modus kann zweimal nacheinander folgen
SERVER_HEADER = "X-Server"


class Mode(StrEnum):
    CALIBRATION = "calibration"
    ASSIGN = "assign"
    LIVE = "live"
    SIMULATION = "simulation"
    NO_CAMERAS = "no_cameras"


class Switch(StrEnum):
    """Ziel eines Schalters: ohne Kameras oder mit ihnen weiter."""

    SIMULATION = "simulation"
    CAMERA = "camera"


SWITCHES = {
    Mode.CALIBRATION: (Switch.SIMULATION,),
    Mode.ASSIGN: (),
    Mode.LIVE: (Switch.SIMULATION,),
    Mode.SIMULATION: (Switch.CAMERA,),
    Mode.NO_CAMERAS: (Switch.CAMERA, Switch.SIMULATION),
}


class SwitchBody(BaseModel):
    mode: Switch


def add_mode_route(
    app: FastAPI, mode: Mode, switch: Callable[[Switch], None] | None = None
) -> None:
    """Vor dem Einhängen statischer Dateien unter / aufrufen. Ohne `switch` kein Schalter."""
    switches = SWITCHES[mode] if switch else ()

    server = uuid4().hex

    @app.get("/api/mode")
    def current(response: Response) -> dict:
        response.headers[SERVER_HEADER] = server
        return {"mode": mode, "switches": list(switches)}

    if not switch:
        return

    # Der JSON-Body verhindert, dass fremde Seiten ohne Preflight umschalten
    @app.post("/api/mode")
    def change(body: SwitchBody) -> dict:
        if body.mode not in switches:
            raise HTTPException(409, "Dorthin lässt sich hier nicht wechseln.")
        switch(body.mode)
        return {}
