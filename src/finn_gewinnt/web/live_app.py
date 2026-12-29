"""HTTP-Schnittstelle der Live-Anzeige."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from finn_gewinnt.domain import board
from finn_gewinnt.web.app import ALLOWED_HOSTS, STATIC_DIR, jpeg
from finn_gewinnt.web.session import LiveSession


def create_live_app(session: LiveSession) -> FastAPI:
    app = FastAPI(title="finn-gewinnt")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(STATIC_DIR / "live.html")

    @app.get("/api/board")
    def geometry() -> dict:
        return {
            "sectors": board.SECTORS,
            "board": board.BOARD_RADIUS,
            "rings": {
                "bull": board.BULL_RADIUS,
                "outer_bull": board.OUTER_BULL_RADIUS,
                "triple": [board.TRIPLE_INNER_RADIUS, board.TRIPLE_OUTER_RADIUS],
                "double": [board.DOUBLE_INNER_RADIUS, board.DOUBLE_OUTER_RADIUS],
            },
            "cameras": session.cameras,
        }

    @app.get("/api/state")
    def state() -> dict:
        return session.snapshot()

    @app.get("/api/frames/{name}.jpg")
    def frame(name: str) -> Response:
        image = session.image(name)
        if image is None:
            raise HTTPException(404, f"Noch kein Bild von {name}.")
        return jpeg(image)

    @app.post("/api/next")
    def next_turn(body: dict) -> dict:
        # Der JSON-Body verhindert, dass fremde Seiten ohne Preflight auslösen
        session.next_turn()
        return session.snapshot()

    app.mount("/", StaticFiles(directory=STATIC_DIR))
    return app
