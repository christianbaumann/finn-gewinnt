---
id: 04
status: done
dependencies:
- 01
- 03
---

# Task 04: Simulation in `start`

**Ergebnis:** `start` erreicht die Simulation per `--simulate`, per Schalter und als Angebot bei fehlenden Kameras; ihre Spiele bleiben vom Kamerabetrieb getrennt.

## References

* `design.md#simulation-auf-drei-wegen`
* `design.md#eigene-ablage-für-die-simulation`
* `design.md#ablauf`
* `design.md#schnittstellen`
* `src/finn_gewinnt/cli.py`
* `web/server.py`, `web/mode_app.py`
* `web/static/mode.js`, `live.html`, `index.html`
* `tests/test_cli.py`, `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [x] `--simulate`, Moduswahl um Simulation und "Keine Kameras" erweitern
* [x] `POST /api/mode` und Schalter auf Spielseite, Erstkalibrierung und Seite "Keine Kameras"
* [x] Seite "Keine Kameras": Meldung des `CameraError`, "Erneut suchen", "Simulation starten"
* [x] Spiele und Spieler der Simulation unter `data/simulation/`
* [x] README und `docs/bedienung.md`: Simulation

## Verification

* [x] `start --simulate` läuft ohne Kameras und Kalibrierung
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] Ohne Kameras zeigt `start` die Meldung; "Erneut suchen" mit angesteckten Kameras führt weiter
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] Wechsel in die Simulation und zurück: die Kameras werden freigegeben und neu geöffnet, das Kameraspiel läuft weiter
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] Zurück in den Kamerabetrieb ohne Kalibrierung führt ins Kalibrieren
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] Ein Testspiel erscheint weder in `data/games/` noch `data/players.json`
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] `live` zeigt keinen Schalter
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
  **Note:** `tests/test_cli.py`, `tests/test_live_start.py`, `tests/test_browser.py` mit Fake-Kameras, Windows-Läufe 52940893793 und 52942219158; echte Kameras in Task 05

## Notes

Abweichungen vom Design:

* "Keine Kameras" liegt in `web/no_cameras_app.py` statt `mode_app.py` (sonst Importzyklus)
* "Erneut suchen" öffnet die Kameras probeweise; fehlen sie weiter, 409 und der Server bleibt
* `GET /api/mode` sendet `X-Server`, damit die Seite auch bei gleichem Modus neu lädt
* Die Zuordnung von Hand hat keinen Schalter (das Design nennt dort keinen)
