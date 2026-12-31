---
id: 01
status: done
dependencies: []
---

# Task 01: `start` mit Kalibrierung zuerst

**Ergebnis:** `uv run finn-gewinnt start` führt ohne Kalibrierung erst durch das Kalibrieren und zeigt danach unter derselben Adresse die Spielseite.

## References

* `design.md#ablauf`
* `design.md#jeder-modus-ist-ein-eigener-server`
* `design.md#kalibrierung-zuerst-wenn-keine-da-ist`
* `design.md#schnittstellen`
* `src/finn_gewinnt/cli.py`: `_live`, `build_parser`
* `src/finn_gewinnt/web/server.py`: `serve`, `choose_cameras`, `serve_live`
* neu: `src/finn_gewinnt/web/mode_app.py`, `web/static/mode.js`
* `web/static/app.js` (`save`), `assign.js` (`openLive`), `web/assign_app.py` (liefert Skripte einzeln aus)
* `tests/test_cli.py`, `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [x] Befehl `start` mit `--port`, `--data`, `--turns`
* [x] Moduswahl als Schleife: Kalibrierung fehlt, ist unlesbar oder hat nicht alle 3 Kameras -> Erstkalibrierung, sonst wie `live` (samt Zuordnung von Hand). Ursache ins Terminal
* [x] `GET /api/mode` auf den Servern für Kalibrierung, Zuordnung und Spiel
* [x] `mode.js`: auf den Zielmodus warten und neu laden, ersetzt `openLive` in `assign.js`
* [x] Erstkalibrierung endet nach "Speichern", die Seite wartet auf die Spielseite
* [x] README (Start) und `docs/bedienung.md` auf `start` anpassen, `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [x] Ohne Kalibrierung: kalibrieren, "Speichern", die Spielseite erscheint ohne weiteren Befehl
  **Note:** `test_start_calibrates_and_then_shows_the_game_page`, `tests/test_cli.py`; Windows-Lauf 52937754289
* [x] Mit vollständiger Kalibrierung erscheint sofort die Spielseite
  **Note:** `tests/test_cli.py`
* [x] Eine kaputte `meta.json` führt in die Kalibrierung und nennt die Ursache im Terminal
  **Note:** `tests/test_cli.py`
* [x] `web` und `live` verhalten sich wie bisher
  **Note:** bestehende Tests, Lauf 52937754289
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
  **Note:** Lauf 52937754289 (152 passed), Ruff lokal

## Notes

* `server.py` liefert noch keinen Folgemodus, kommt mit `POST /api/mode` in Task 04
* `POST /api/save` meldet zusätzlich `continues`; eine unlesbare `meta.json` wird beim Speichern ersetzt
