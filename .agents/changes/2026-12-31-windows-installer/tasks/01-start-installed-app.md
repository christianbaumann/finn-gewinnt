---
id: 01
dependencies: []
---

# Task 01: Installierte App starten

**Ergebnis:** `python -m finn_gewinnt.desktop` startet mit Daten unter `%LOCALAPPDATA%\finn-gewinnt`, öffnet den Browser und zeigt Fehler deutsch, bis Enter gedrückt wird.

## References

* `design.md#start-der-installierten-app`
* `design.md#konsole-und-standardbrowser`
* `design.md#fester-datenordner`
* neu: `src/finn_gewinnt/desktop.py`, `tests/test_desktop.py`
* nur lesen: `src/finn_gewinnt/cli.py` (`main`, `build_parser`), `web/mode_app.py`
* Voraussetzung: `2026-12-31-one-ui` ist in `main`
* Feature-Dateien: keine

## Work

* [ ] `desktop.main(argv)` reicht die Argumente an `cli.main(["start", ...])` weiter (`--port`, `--simulate`)
* [ ] `chdir` nach `%LOCALAPPDATA%\finn-gewinnt`, `FINN_GEWINNT_INSTALLED=1` setzen
* [ ] Antwortet `/api/mode` auf dem Port: nur den Browser öffnen. Port anders belegt: Fehler
* [ ] Browser einmal öffnen, sobald der erste Server antwortet
* [ ] Ausgaben zusätzlich nach `log\` (UTF-8), das Log des vorigen Starts bleibt
* [ ] Bei Fehler auf Enter warten (auch ohne Eingabekanal nicht abstürzen); unerwartete Ausnahmen: kurze Meldung, Traceback nur ins Log
* [ ] `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [ ] Spiele, Spieler und Kalibrierung landen unter `%LOCALAPPDATA%\finn-gewinnt\data`
* [ ] Ein zweiter Start öffnet nur den Browser
* [ ] Belegter Port und `CameraError` geben eine deutsche Meldung ohne Traceback
* [ ] `uv run finn-gewinnt start` aus dem Repo verhält sich wie bisher
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
