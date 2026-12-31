"""Seite "Keine Kameras": Meldung, erneut suchen oder simulieren."""

from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse

from finn_gewinnt.cameras.source import CameraError
from finn_gewinnt.web.app import ALLOWED_HOSTS, STATIC_DIR, revalidate, start_page
from finn_gewinnt.web.mode_app import Mode, Switch, add_mode_route


def create_no_cameras_app(
    problem: str, search: Callable[[], None], switch: Callable[[Switch], None]
) -> FastAPI:
    """`search` wirft CameraError, solange die Kameras fehlen: dann bleibt die Seite."""
    app = FastAPI(title="finn-gewinnt")
    revalidate(app)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

    @app.exception_handler(CameraError)
    def camera_error(request: Request, error: CameraError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=409)

    def searched(target: Switch) -> None:
        if target is Switch.CAMERA:
            search()
        switch(target)

    @app.get("/")
    def page() -> FileResponse:
        return start_page("nocameras.html")

    @app.get("/mode.js")
    def mode_script() -> FileResponse:
        return FileResponse(STATIC_DIR / "mode.js")

    @app.get("/favicon.ico")
    def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.ico")

    @app.get("/api/problem")
    def message() -> dict:
        return {"detail": problem}

    add_mode_route(app, Mode.NO_CAMERAS, searched)
    return app
