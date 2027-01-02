"""Spieler und Spiele als JSON unter dem Datenordner."""

import json
import logging
import threading
from collections.abc import Iterator, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.domain.board import BoardPoint
from finn_gewinnt.domain.games import DEFAULT_TYPE, create
from finn_gewinnt.domain.history import Played
from finn_gewinnt.domain.match import DuplicatePlayerError, GameError, Match, check_name
from finn_gewinnt.domain.turn import Confidence, Correction, Dart

NAME_FORMAT = "%Y%m%d-%H%M%S-%f"
# Felder einer Spieldatei, alle übrigen sind Einstellungen der Spielart
COMMON_KEYS = frozenset(("status", "type", "players", "legs_to_win", "turns", "confirmed"))

log = logging.getLogger(__name__)


class Status(Enum):
    RUNNING = "läuft"
    FINISHED = "fertig"
    ABORTED = "abgebrochen"


def _write(path: Path, content: object) -> None:
    """Erst in eine Nebendatei, dann umbenennen: die Datei ist nie halb geschrieben."""
    draft = path.with_name(f"{path.name}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        draft.replace(path)
    except OSError as error:
        raise RecordingError(f"Speichern nach {path} fehlgeschlagen: {error}") from error


def _position(point: BoardPoint | None) -> list[float] | None:
    return [point.x, point.y] if point else None


def _point(position: list[float] | None) -> BoardPoint | None:
    return None if position is None else BoardPoint(float(position[0]), float(position[1]))


def _dart_entry(dart: Dart) -> dict:
    """`field` steht nur zum Lesen dabei, es folgt aus Position und Korrektur."""
    correction = dart.correction
    return {
        "field": dart.score.label if dart.score else None,
        "position": _position(dart.point),
        "cameras": dart.cameras,
        "confidence": dart.confidence.value,
        "correction": {"position": _position(correction.point)} if correction else None,
        "by_hand": dart.by_hand,
    }


def _dart(entry: dict) -> Dart:
    correction = entry["correction"]
    return Dart(
        _point(entry["position"]),
        int(entry["cameras"]),
        Confidence(entry["confidence"]),
        None if correction is None else Correction(_point(correction["position"])),
        bool(entry["by_hand"]),
    )


def _date(name: str) -> datetime | None:
    try:
        return datetime.strptime(name, NAME_FORMAT).replace(microsecond=0)
    except ValueError:
        return None


class GameStorage:
    def __init__(self, folder: Path):
        self.folder = folder
        self._games = folder / "games"
        self._players = folder / "players.json"
        self._lock = threading.Lock()  # Anfragen laufen nebeneinander

    def new_game_name(self) -> str:
        """Die Zeit, falls vergeben eine Mikrosekunde später: die Sortierung bleibt."""
        moment = datetime.now()
        while (self._games / f"{moment:{NAME_FORMAT}}.json").exists():
            moment += timedelta(microseconds=1)
        return f"{moment:{NAME_FORMAT}}"

    def save_game(
        self,
        name: str,
        game: Match,
        status: Status,
        confirmed: Mapping[int, Path] | None = None,  # Nummer der Aufnahme und ihr Ordner
    ) -> None:
        content = {
            "status": status.value,
            "type": game.type,
            "players": game.players,
            "legs_to_win": game.legs_to_win,
            **game.options(),
            "turns": [[_dart_entry(dart) for dart in darts] for darts in game.turns],
            "confirmed": {str(turn): str(folder) for turn, folder in (confirmed or {}).items()},
        }
        _write(self._games / f"{name}.json", content)

    def load_running_game(self) -> tuple[str, Match, dict[int, Path]] | None:
        """Das jüngste lesbare Spiel, wenn es noch läuft."""
        for name, status, game, confirmed in self._stored_games():
            return (name, game, confirmed) if status is Status.RUNNING else None
        return None

    def finished_games(self) -> list[Played]:
        """Alle lesbaren beendeten Spiele, das neueste zuerst."""
        return [
            Played(name, _date(name), game)
            for name, status, game, _ in self._stored_games()
            if status is Status.FINISHED
        ]

    def delete_game(self, name: str) -> bool:
        """Löscht ein beendetes Spiel, False, wenn es keines dieses Namens gibt."""
        # Nur Namen aus der Liste, so führt keiner aus dem Ordner hinaus
        if all(played.id != name for played in self.finished_games()):
            return False
        path = self._games / f"{name}.json"
        try:
            path.unlink(missing_ok=True)
        except OSError as error:
            raise RecordingError(f"Löschen von {path} fehlgeschlagen: {error}") from error
        return True

    def _stored_games(self) -> Iterator[tuple[str, Status, Match, dict[int, Path]]]:
        """Lesbare Spiele, das neueste zuerst: Namen sind nach der Zeit sortiert."""
        for path in sorted(self._games.glob("*.json"), reverse=True):
            try:
                content = json.loads(path.read_text(encoding="utf-8"))
                status = Status(content["status"])
                game = create(
                    content.get("type", DEFAULT_TYPE),
                    content["players"],
                    int(content["legs_to_win"]),
                    {key: value for key, value in content.items() if key not in COMMON_KEYS},
                )
                turns = tuple(tuple(map(_dart, darts)) for darts in content["turns"])
                game = replace(game, turns=turns)
                # Ältere Dateien kennen keine bestätigten Aufnahmen
                confirmed = {
                    int(turn): Path(folder) for turn, folder in content.get("confirmed", {}).items()
                }
            except (OSError, ValueError, LookupError, TypeError, AttributeError, GameError):
                log.warning("%s ist kein lesbares Spiel und wird übersprungen.", path)
                continue
            yield path.stem, status, game, confirmed

    def players(self) -> list[str]:
        if not self._players.exists():
            return []
        try:
            names = json.loads(self._players.read_text(encoding="utf-8"))
            if not (isinstance(names, list) and all(isinstance(name, str) for name in names)):
                raise ValueError("keine Liste von Namen")
        except (OSError, ValueError) as error:
            log.warning("%s ist unlesbar: %s", self._players, error)
            raise RecordingError(f"Keine lesbaren Spieler in {self._players}.") from error
        return names

    def add_player(self, name: str) -> list[str]:
        name = name.strip()
        check_name(name)
        with self._lock:
            names = self.players()
            if name in names:
                raise DuplicatePlayerError("Jeder Name darf nur einmal vorkommen.")
            _write(self._players, [*names, name])
            return [*names, name]

    def remove_player(self, name: str) -> list[str]:
        with self._lock:
            names = self.players()
            remaining = [other for other in names if other != name]
            if remaining != names:
                _write(self._players, remaining)
            return remaining
