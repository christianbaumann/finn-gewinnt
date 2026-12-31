"""HTTP-Schnittstelle für Kameraauswahl und Kalibrierung."""

from collections.abc import Callable, Collection
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, FiniteFloat

from finn_gewinnt import storage
from finn_gewinnt.cameras.live import suggest_cameras
from finn_gewinnt.cameras.source import (
    CAMERA_COUNT,
    CameraError,
    CameraMissingError,
    RecordingError,
)
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision.calibration import (
    Calibration,
    calibrate,
    click_points,
    match_cameras,
)
from finn_gewinnt.web.cameras import CameraCatalog
from finn_gewinnt.web.mode_app import Mode, Switch, add_mode_route
from finn_gewinnt.web.overlay import outlines

STATIC_DIR = Path(__file__).parent / "static"
# Schutz vor fremden Seiten, die per DNS-Umleitung auf den Server zugreifen
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


class Selection(BaseModel):
    ids: list[str]


class Clicks(BaseModel):
    points: list[tuple[FiniteFloat, FiniteFloat]]


class Click(BaseModel):
    point: tuple[FiniteFloat, FiniteFloat]


def jpeg(image: np.ndarray) -> Response:
    encoded = cv2.imencode(".jpg", image)[1].tobytes()
    return Response(encoded, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def revalidate(app: FastAPI) -> None:
    """Der Browser fragt jede Datei nach, sonst läuft nach einem Update das alte Skript."""

    @app.middleware("http")
    async def no_cache(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("Cache-Control", "no-cache")
        return response


def start_page(name: str) -> FileResponse:
    """Alle Startseiten liegen unter /, eine zwischengespeicherte wäre die falsche."""
    return FileResponse(STATIC_DIR / name, headers={"Cache-Control": "no-store"})


def create_app(
    catalog: CameraCatalog,
    data_dir: Path,
    counts: Collection[int] = (CAMERA_COUNT,),
    on_save: Callable[[], None] | None = None,
    continues: bool = False,
    switch: Callable[[Switch], None] | None = None,
) -> FastAPI:
    """`counts`: erlaubte Anzahlen zusammen aufgenommener und gespeicherter Kameras.

    `continues`: nach dem Speichern folgt unter derselben Adresse der nächste Schritt.
    """
    app = FastAPI(title="finn-gewinnt")
    revalidate(app)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    images: dict[str, np.ndarray] = {}
    camera_ids: dict[str, str] = {}
    calibrations: dict[str, Calibration] = {}

    @app.exception_handler(CameraError)
    def camera_error(request: Request, error: CameraError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=400)

    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "Ungültige Anfrage."}, status_code=422)

    def image_of(name: str) -> np.ndarray:
        if name not in images:
            raise HTTPException(404, f"Kein Bild von {name}. Erst Kameras wählen.")
        return images[name]

    def click_hints() -> dict[str, list]:
        """Klickpunkte aus der gespeicherten Kalibrierung, zugeordnet am Bild."""
        try:
            saved = storage.load_calibrations(data_dir)
            references = storage.load_references(data_dir)
        except RecordingError:
            return {}
        hints = {}
        for name, (_, calibration) in saved.items():
            # einzeln, damit auch beim Neukalibrieren einer Kamera Hinweise erscheinen
            found = match_cameras({name: references[name]}, {name: calibration}, images)
            if found:
                hints[found[name]] = click_points(calibration)
        return hints

    @app.get("/")
    def page() -> FileResponse:
        return start_page("index.html")

    @app.get("/api/cameras")
    def list_cameras() -> list[dict]:
        found = catalog.cameras()
        suggested = suggest_cameras(found)
        return [{"id": c.unique_id, "name": c.name, "suggested": c in suggested} for c in found]

    @app.get("/api/preview.jpg")
    def preview(id: str) -> Response:
        return jpeg(catalog.capture([id])[0].image)

    @app.post("/api/capture")
    def capture(selection: Selection) -> dict:
        if len(set(selection.ids)) != len(selection.ids) or len(selection.ids) not in counts:
            allowed = " oder ".join(map(str, counts))
            raise CameraMissingError(f"Es braucht {allowed} verschiedene Kameras.")
        frames = catalog.capture(selection.ids)
        images.clear()
        camera_ids.clear()
        calibrations.clear()
        for frame, unique_id in zip(frames, selection.ids, strict=True):
            images[frame.camera] = frame.image
            camera_ids[frame.camera] = unique_id
        return {"cameras": list(images), "hints": click_hints()}

    @app.get("/api/frames/{name}.jpg")
    def frame(name: str) -> Response:
        return jpeg(image_of(name))

    @app.post("/api/calibrate/{name}")
    def calibrate_camera(name: str, clicks: Clicks) -> dict:
        image = image_of(name)
        calibrations.pop(name, None)
        result = calibrate(image, clicks.points)
        if images.get(name) is not image:
            raise HTTPException(409, "Inzwischen neu aufgenommen. Bitte erneut klicken.")
        calibrations[name] = result
        return outlines(calibrations[name])

    @app.post("/api/score/{name}")
    def score(name: str, click: Click) -> dict:
        if name not in calibrations:
            raise HTTPException(404, f"{name} ist nicht kalibriert.")
        result = score_at(calibrations[name].point_to_board(click.point))
        return {"label": result.label, "points": result.points}

    @app.post("/api/save")
    def save(body: dict) -> dict:
        # Der JSON-Body verhindert, dass fremde Seiten ohne Preflight speichern
        if not images or len(calibrations) != len(images):
            raise HTTPException(400, "Erst alle Kameras kalibrieren.")
        storage.save_calibration(data_dir, images, camera_ids, calibrations)
        if on_save:
            on_save()
        return {"folder": str(data_dir), "continues": continues}

    add_mode_route(app, Mode.CALIBRATION, switch)
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True))
    return app
