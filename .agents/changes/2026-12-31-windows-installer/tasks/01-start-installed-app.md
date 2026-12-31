---
id: 01
status: done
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

* [x] `desktop.main(argv)` reicht die Argumente an `cli.main(["start", ...])` weiter (`--port`, `--simulate`)
* [x] `chdir` nach `%LOCALAPPDATA%\finn-gewinnt`, `FINN_GEWINNT_INSTALLED=1` setzen
* [x] Antwortet `/api/mode` auf dem Port: nur den Browser öffnen. Port anders belegt: Fehler
* [x] Browser einmal öffnen, sobald der erste Server antwortet
* [x] Ausgaben zusätzlich nach `log\` (UTF-8), das Log des vorigen Starts bleibt
* [x] Bei Fehler auf Enter warten (auch ohne Eingabekanal nicht abstürzen); unerwartete Ausnahmen: kurze Meldung, Traceback nur ins Log
* [x] `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [x] Spiele, Spieler und Kalibrierung landen unter `%LOCALAPPDATA%\finn-gewinnt\data`
* [x] Ein zweiter Start öffnet nur den Browser
* [x] Belegter Port und `CameraError` geben eine deutsche Meldung ohne Traceback
* [x] `uv run finn-gewinnt start` aus dem Repo verhält sich wie bisher
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün

## Notes

* Verifiziert: `tests/test_desktop.py`, `tests/test_cli.py` (Windows-Lauf 52947313388), Prozessläufe mit `--simulate` und `LOCALAPPDATA` im Temp-Ordner. Kalibrierpfad nur per Code (relativ nach `chdir`), `CameraError` nur per Test
* Ausnahmen, die die App nicht beenden (Request-Handler, `LiveSession`-Thread), zeigen ihren Traceback weiter auch in der Konsole; "nur ins Log" gilt für fatale Fehler
* Zweitstart, bevor der erste Server antwortet, startet eine zweite Instanz (Folge des Designs)
* Von Hand unter Windows: Browser öffnet, Fenster bleibt bei Fehler bis Enter, Umlaute, Fenster schließen beendet, Log-Wechsel bei laufender Instanz, Kalibrierung unter `%LOCALAPPDATA%`
