"""Endpunkte des Verlaufs je Spieler."""

from dataclasses import asdict

from fastapi import FastAPI, HTTPException

from finn_gewinnt.domain.history import history, player_names
from finn_gewinnt.domain.match import check_name
from finn_gewinnt.web.session import LiveSession, RunningGameError


def add_history_routes(app: FastAPI, session: LiveSession) -> None:
    """Nur für eine Sitzung mit Speicher."""

    @app.get("/api/history")
    def of_player(player: str | None = None) -> dict:
        """Ohne `player` nur die Namen mit beendeten Spielen."""
        games = session.store.finished_games()
        if player is None:
            return {"players": player_names(games)}
        name = player.strip()
        check_name(name)
        return {"player": name, "types": [asdict(entry) for entry in history(name, games)]}

    # DELETE löst bei fremden Seiten einen Preflight aus
    @app.delete("/api/history/{game}")
    def delete(game: str) -> dict:
        try:
            deleted = session.delete_game(game)
        except RunningGameError as error:
            raise HTTPException(409, str(error)) from error
        if not deleted:
            raise HTTPException(404, "Dieses Spiel gibt es nicht.")
        return {"deleted": game}
