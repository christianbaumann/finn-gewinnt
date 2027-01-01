---
id: 04
status: open
dependencies: []
---

# Task 04: Zeit bis zum Treffer vergleichen

**Ergebnis:** Ein Befehl zeigt auf jedem Rechner, wie schnell zwei Stände erkennen und anzeigen und ob sie dasselbe lesen.

## References

* PR 1, Feature-Branch `2027-01-01-faster-detection`
* `design.md#vorhernachher`
* `design.md#vorher-und-nachher-mit-einem-werkzeug`
* Neu: `tools/time_detection.py`, `tests/test_time_detection.py`
* `docs/bedienung.md` (Befehle)
* Nur lesen: `tests/sequence.py` (Bildfolgen), `tests/test_browser.py` (`serve`), `web/session.py` (`LiveSession`), `accuracy.py`
* Bilder: `tests/fixtures/dart-*`, `real-*`, mit `--turns` auch `data/turns*`
* Feature-Dateien: keine

## Work

* [ ] Jeden Stand in einem eigenen Prozess mit dem Code seines Checkouts messen, nur Schnittstellen nutzen, die es auf `main` schon gibt
* [ ] Rechenzeit: `Scene.update` in Ruhe und `recognize` je Dart
* [ ] Anzeige: Bildfolge in Echtzeit mit 30 fps an `LiveSession`, Zeit bis der Treffer im Browser steht. Startzeit gegen den Abfragetakt streuen
* [ ] Alt und neu abwechselnd, Tabelle mit Median, langsamstem Wert und Differenz
* [ ] Felder und Status beider Stände vergleichen, Abweichungen einzeln nennen und mit Fehlercode enden
* [ ] Ohne `--before` nur den eigenen Stand messen
* [ ] Befehl samt Anlegen des alten Worktrees in `bedienung.md`, auch für Windows

## Verification

* [ ] Gleicher Stand gegen sich selbst: Differenz nahe 0, keine Abweichung
* [ ] Künstlich verlangsamter oder anders lesender Stand wird erkannt
* [ ] Der gemeldete Code stammt nachweislich aus dem jeweiligen Checkout, auch `live.js`
* [ ] Läuft unter Windows (`gh workflow run windows.yml` mit `tests/test_time_detection.py`)
* [ ] Ein Vergleich mit den Bildern aus `tests/fixtures` dauert höchstens wenige Minuten
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
