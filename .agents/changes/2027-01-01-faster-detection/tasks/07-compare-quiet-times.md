---
id: 07
status: done
dependencies: []
---

# Task 07: Ruhezeiten an Bildserien vergleichen

**Ergebnis:** Ein Bericht zeigt je Ruhezeit, welche Würfe richtig, falsch, doppelt oder gar nicht gelesen werden.

## References

* PR 2, Feature-Branch `2027-01-01-faster-detection-quiet`
* `design.md#pr-2-ruhezeit`
* `design.md#bildserien`
* Neu: `tools/compare_quiet.py`, `tests/test_compare_quiet.py`
* `docs/bedienung.md`, nur der Befehl
* Nur lesen: `vision/scene.py` (`Scene`, `QUIET_S`), `cameras/replay.py` (`ReplaySource`), `tests/sequence.py` (`Clock`)
* Format aus dem Design, nicht auf Task 06 warten: Testserien selbst erzeugen
* Feature-Dateien: keine

## Work

* [x] Je Serie `Scene` mit leerer Scheibe beginnen, bereits steckende Darts aus dem ersten Bild einführen, dann die Serie mit ihren Zeiten abspielen
* [x] Werte von 0,3 s abwärts vergleichen, Vorgabe in Schritten von 0,05 s
* [x] Je Wert: richtig, falsch, doppelt, übersehen, Treffer ohne Wurf, dazu jede Abweichung von 0,3 s einzeln
* [x] Je Wert die Zeit von der ersten Bewegung bis zum Ereignis, ohne Rechenzeit
* [x] Kleinsten Wert nennen, der keinen Wurf anders liest als 0,3 s

## Verification

* [x] Künstliche Serie mit Pause in der Bewegung: kurzer Wert liest doppelt oder falsch, 0,3 s richtig
  * **Note:** `tests/test_compare_quiet.py`: 0,1 s liest falsch, 0,3 s richtig
* [x] Serie mit Sollfeld `null`: jeder Treffer zählt als Fehler
  * **Note:** `tests/test_compare_quiet.py`, Ziehen zählt als richtig
* [x] Serie mit steckenden Darts zählt nur den neuen
  * **Note:** `tests/test_compare_quiet.py`, auch wenn drei Darts zusammen wie eine Hand wirken
* [x] `QUIET_S` im Programm bleibt unverändert
  * **Note:** eigener Test, `vision/scene.py` unverändert
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** Mac und [Windows](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53134760581). Dazu eine Serie aus dem Aufnahmewerkzeug mit Fake-Kameras bis zum Bericht

## Hinweise für Task 08

- Aufruf: `uv run python -m tools.compare_quiet --series <Ordner>`
- 0,00 s heißt ein ruhiges Bild, also keine Reserve. Eine Stufe (0,05 s) über dem kürzesten sicheren Wert bleiben
- Serien mit Bewegung bis an den Rand verwerfen, sie gelten sonst als Abweichung
- Jede Abweichung von 0,3 s macht einen Wert unsicher, auch an Serien, die 0,3 s falsch liest
- An echten Serien noch nicht gelaufen
