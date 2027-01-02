"""HTTP-Schnittstelle der Live-Anzeige."""

from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, FiniteFloat

from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.games import DEFAULT_TYPE, create
from finn_gewinnt.domain.match import GameError
from finn_gewinnt.domain.turn import TurnFullError, UnknownDartError
from finn_gewinnt.game_storage import GameStorage
from finn_gewinnt.web.app import ALLOWED_HOSTS, STATIC_DIR, jpeg, revalidate, start_page
from finn_gewinnt.web.history_app import add_history_routes
from finn_gewinnt.web.mode_app import Mode, Switch, add_mode_route
from finn_gewinnt.web.session import (
    LiveSession,
    NoGameError,
    RecalledTurnError,
    SimulatedError,
    TurnEndedError,
    UndoBlockedError,
)
from finn_gewinnt.web.version_app import add_version_route

ERROR_STATUS = {
    TurnEndedError: 409,
    TurnFullError: 409,
    NoGameError: 409,
    UndoBlockedError: 409,
    RecalledTurnError: 409,
    SimulatedError: 409,
    UnknownDartError: 404,
    RecordingError: 500,
}


class TurnBody(BaseModel):
    turn: int


class GameBody(BaseModel):
    players: tuple[str, ...]  # in Startreihenfolge
    legs_to_win: int
    type: str = DEFAULT_TYPE
    options: dict[str, Any] = {}  # Einstellungen der Spielart


class PlayerBody(BaseModel):
    name: str


class TiebreakBody(BaseModel):
    player: str


class DartBody(TurnBody):
    position: tuple[FiniteFloat, FiniteFloat] | None  # mm, None: Abpraller

    @property
    def point(self) -> BoardPoint | None:
        return BoardPoint(*self.position) if self.position else None


def _failed(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, ERROR_STATUS[type(error)])


def _rejected(request: Request, error: GameError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, 422)


def _add_player_routes(app: FastAPI, store: GameStorage) -> None:
    @app.get("/api/players")
    def players() -> list[str]:
        return store.players()

    @app.post("/api/players")
    def add_player(body: PlayerBody) -> list[str]:
        return store.add_player(body.name)

    # :path, damit auch Namen mit "/" ankommen
    @app.delete("/api/players/{name:path}")
    def remove_player(name: str) -> list[str]:
        return store.remove_player(name)


def create_live_app(
    session: LiveSession,
    calibration_app: FastAPI | None = None,
    switch: Callable[[Switch], None] | None = None,
) -> FastAPI:
    app = FastAPI(title="finn-gewinnt")
    revalidate(app)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

    for error in ERROR_STATUS:
        app.add_exception_handler(error, _failed)
    app.add_exception_handler(GameError, _rejected)

    @app.get("/")
    def page() -> FileResponse:
        return start_page("live.html")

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

    # DELETE und JSON-Body lösen bei fremden Seiten einen Preflight aus
    @app.post("/api/darts")
    def add_dart(body: DartBody) -> dict:
        session.add(body.turn, body.point)
        return session.snapshot()

    @app.post("/api/darts/{index}")
    def correct_dart(index: int, body: DartBody) -> dict:
        session.correct(body.turn, index, body.point)
        return session.snapshot()

    @app.delete("/api/darts/{index}")
    def remove_dart(index: int, turn: int) -> dict:
        session.remove(turn, index)
        return session.snapshot()

    @app.post("/api/confirm")
    def confirm(body: TurnBody) -> dict:
        session.confirm(body.turn)
        return session.snapshot()

    @app.post("/api/game")
    def start_game(body: GameBody) -> dict:
        game = create(body.type, body.players, body.legs_to_win, body.options)
        session.start_game(game)
        return session.snapshot()

    @app.post("/api/game/undo")
    def undo_turn(body: dict) -> dict:
        session.undo()
        return session.snapshot()

    @app.post("/api/game/tiebreak")
    def tiebreak(body: TiebreakBody) -> dict:
        session.choose_winner(body.player)
        return session.snapshot()

    @app.delete("/api/game")
    def end_game() -> dict:
        session.end_game()
        return session.snapshot()

    if session.store:
        _add_player_routes(app, session.store)
        add_history_routes(app, session)

    add_mode_route(app, Mode.SIMULATION if session.simulated else Mode.LIVE, switch)
    add_version_route(app)
    if calibration_app:
        app.mount("/kalibrierung", calibration_app)
    app.mount("/", StaticFiles(directory=STATIC_DIR))
    return app
