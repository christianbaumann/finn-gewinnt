---
id: 01
dependencies: []
status: done
---

# Task 01: Spielarten-Basis, 501 darauf umstellen

**Ergebnis:** 501 spielt sich wie bisher. Eine weitere Spielart lässt sich mit eigenen Dateien und je einer Zeile im Verzeichnis und in `live.html` einhängen.

## References

* `design.md#aufbau`, `design.md#erweiterungspunkte`, `design.md#speicher`
* `src/finn_gewinnt/domain/`: `game.py` wird `match.py` und `x01.py`, neu `games.py`; `statistics.py`
* `src/finn_gewinnt/game_storage.py`, `web/session.py`, `web/live_app.py`, `web/calls.py`, neu `web/games/x01.py`
* `web/static/`: `game.js`, `result.js`, `players.js`, `live.html`, neu `games/x01.js`
* `tests/`: `test_game.py`, `test_game_storage.py`, `test_session.py`, `test_calls.py`, `test_statistics.py`, `test_browser.py`, `conftest.py`
* `CLAUDE.md` (Aufbau)
* Feature-Dateien: keine

## Work

* [x] Spielerneutrales (Spieler, Legs, Aufnahmen, Rückgängig, Fehler) nach `domain/match.py`, 501-Regeln nach `domain/x01.py`
* [x] Verzeichnis `type` -> Klasse in `domain/games.py`, dazu `options()` und `from_options()`
* [x] `GameStorage` speichert `type` und Optionen, ohne `type` ist es 501
* [x] Zustand, Ansagen und Ergebnis von 501 nach `web/games/x01.py`, `LiveSession` wählt nach `type`
* [x] `POST /api/game` nimmt `type` und `options`, `GET /api/state` meldet `game.type`
* [x] Frontend: Spielart wählen; je Spielart ein Modul für Einstellungen, Felder je Spieler (Double Out), Spielstand, Ergebnis, Revanche
* [x] Gemeinsame Browser-Helfer aus `test_browser.py` in eine eigene Datei, damit neue Spielarten eigene Testdateien bekommen

## Verification

* [x] Eine vor dem Umbau gespeicherte Spieldatei lädt und läuft weiter
  **Note:** `tests/test_game_storage.py`, dazu 230 mit altem Code geschriebene Dateien gegengeprüft
* [x] Spiel, Rückgängig, Revanche, Ergebnis und Ansagen bei 501 verhalten sich unverändert (Unit, Session, Browser)
  **Note:** Unit und Session lokal, Vergleich alt gegen neu, Browser im Windows-Lauf 53283198905
* [x] Ein unbekannter `type` wird beim Start mit 422 abgelehnt, eine solche Datei beim Laden übersprungen
  **Note:** `tests/test_session.py`, `tests/test_game_storage.py`
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** lokal und Windows-Lauf 53283198905

## Notizen

* 501 heißt als Spielart `x01` (wie die Module); das Design nennt keinen Wert
* `domain/games.py` braucht je Spiel einen Import und einen Eintrag
* Statistik von 501 bleibt in `statistics.py`, neue Spiele legen ihre in `domain/<type>.py`
