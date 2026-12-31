---
id: 04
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

* [ ] `--simulate`, Moduswahl um Simulation und "Keine Kameras" erweitern
* [ ] `POST /api/mode` und Schalter auf Spielseite, Erstkalibrierung und Seite "Keine Kameras"
* [ ] Seite "Keine Kameras": Meldung des `CameraError`, "Erneut suchen", "Simulation starten"
* [ ] Spiele und Spieler der Simulation unter `data/simulation/`
* [ ] README und `docs/bedienung.md`: Simulation

## Verification

* [ ] `start --simulate` läuft ohne Kameras und Kalibrierung
* [ ] Ohne Kameras zeigt `start` die Meldung; "Erneut suchen" mit angesteckten Kameras führt weiter
* [ ] Wechsel in die Simulation und zurück: die Kameras werden freigegeben und neu geöffnet, das Kameraspiel läuft weiter
* [ ] Zurück in den Kamerabetrieb ohne Kalibrierung führt ins Kalibrieren
* [ ] Ein Testspiel erscheint weder in `data/games/` noch `data/players.json`
* [ ] `live` zeigt keinen Schalter
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
