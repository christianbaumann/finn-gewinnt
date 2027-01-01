---
id: 07
status: open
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

* [ ] Je Serie `Scene` mit leerer Scheibe beginnen, bereits steckende Darts aus dem ersten Bild einführen, dann die Serie mit ihren Zeiten abspielen
* [ ] Werte von 0,3 s abwärts vergleichen, Vorgabe in Schritten von 0,05 s
* [ ] Je Wert: richtig, falsch, doppelt, übersehen, Treffer ohne Wurf, dazu jede Abweichung von 0,3 s einzeln
* [ ] Je Wert die Zeit von der ersten Bewegung bis zum Ereignis, ohne Rechenzeit
* [ ] Kleinsten Wert nennen, der keinen Wurf anders liest als 0,3 s

## Verification

* [ ] Künstliche Serie mit Pause in der Bewegung: kurzer Wert liest doppelt oder falsch, 0,3 s richtig
* [ ] Serie mit Sollfeld `null`: jeder Treffer zählt als Fehler
* [ ] Serie mit steckenden Darts zählt nur den neuen
* [ ] `QUIET_S` im Programm bleibt unverändert
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
