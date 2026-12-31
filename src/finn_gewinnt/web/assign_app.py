"""HTTP-Schnittstelle zur Zuordnung der Kameras von Hand."""

from collections.abc import Callable, Mapping

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from finn_gewinnt.web.app import ALLOWED_HOSTS, STATIC_DIR, jpeg, revalidate, start_page
from finn_gewinnt.web.mode_app import Mode, add_mode_route


class Assignment(BaseModel):
    cameras: dict[str, str]  # Kameraname -> Schlüssel des aktuellen Bilds


def create_assign_app(
    references: Mapping[str, np.ndarray],
    images: Mapping[str, np.ndarray],
    done: Callable[[dict[str, str]], None],
) -> FastAPI:
    app = FastAPI(title="finn-gewinnt")
    revalidate(app)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    groups = {"reference": references, "current": images}

    @app.get("/")
    def page() -> FileResponse:
        return start_page("assign.html")

    @app.get("/assign.js")
    def script() -> FileResponse:
        return FileResponse(STATIC_DIR / "assign.js")

    @app.get("/mode.js")
    def mode_script() -> FileResponse:
        return FileResponse(STATIC_DIR / "mode.js")

    @app.get("/favicon.ico")
    def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.ico")

    add_mode_route(app, Mode.ASSIGN)

    @app.get("/api/cameras")
    def cameras() -> dict:
        return {"reference": sorted(references), "current": sorted(images)}

    @app.get("/api/{group}/{name}.jpg")
    def image(group: str, name: str) -> Response:
        if name not in groups.get(group, {}):
            raise HTTPException(404, "Kein solches Bild.")
        return jpeg(groups[group][name])

    @app.post("/api/assign")
    def assign(assignment: Assignment) -> dict:
        chosen = assignment.cameras
        if set(chosen) != set(references) or sorted(chosen.values()) != sorted(images):
            raise HTTPException(400, "Jedes aktuelle Bild genau einmal wählen.")
        done(chosen)
        return {}

    return app
