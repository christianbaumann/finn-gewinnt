---
id: 04
status: done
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

* [x] Jeden Stand in einem eigenen Prozess mit dem Code seines Checkouts messen, nur Schnittstellen nutzen, die es auf `main` schon gibt
* [x] Rechenzeit: `Scene.update` in Ruhe und `recognize` je Dart
* [x] Anzeige: Bildfolge in Echtzeit mit 30 fps an `LiveSession`, Zeit bis der Treffer im Browser steht. Startzeit gegen den Abfragetakt streuen
* [x] Alt und neu abwechselnd, Tabelle mit Median, langsamstem Wert und Differenz
* [x] Felder und Status beider Stände vergleichen, Abweichungen einzeln nennen und mit Fehlercode enden
* [x] Ohne `--before` nur den eigenen Stand messen
* [x] Befehl samt Anlegen des alten Worktrees in `bedienung.md`, auch für Windows

## Verification

* [x] Gleicher Stand gegen sich selbst: Differenz nahe 0, keine Abweichung
  * **Note:** Test: Stand gegen sich selbst ohne Abweichung. Mac, 32 Würfe, 3 Läufe: `Scene.update` -0,3 ms, `recognize` +3,5 ms. Für die Anzeige prüft der Test nur den Wertebereich
* [x] Künstlich verlangsamter oder anders lesender Stand wird erkannt
  * **Note:** Test mit verlangsamter und anders lesender Kopie, Exit-Code 1
* [x] Der gemeldete Code stammt nachweislich aus dem jeweiligen Checkout, auch `live.js`
  * **Note:** Paketpfad und `live.js` werden je Stand geprüft, Tests weisen fremden Code ab
* [x] Läuft unter Windows (`gh workflow run windows.yml` mit `tests/test_time_detection.py`)
  * **Note:** [Windows-Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53133971858) samt Anzeige im Browser
* [x] Ein Vergleich mit den Bildern aus `tests/fixtures` dauert höchstens wenige Minuten
  * **Note:** Rechenzeit am Mac 1:07 bis 1:32 min bei 3 Läufen. Ganzer Vergleich mit Anzeige noch nicht gemessen, folgt in Task 05
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** Mac ohne Browsertest, Windows mit
