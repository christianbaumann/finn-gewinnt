"""Welcher Schritt unter der Adresse gerade läuft."""

from enum import StrEnum

from fastapi import FastAPI


class Mode(StrEnum):
    CALIBRATION = "calibration"
    ASSIGN = "assign"
    LIVE = "live"


def add_mode_route(app: FastAPI, mode: Mode) -> None:
    """Vor dem Einhängen statischer Dateien unter / aufrufen."""

    @app.get("/api/mode")
    def current() -> dict:
        return {"mode": mode, "switches": []}
