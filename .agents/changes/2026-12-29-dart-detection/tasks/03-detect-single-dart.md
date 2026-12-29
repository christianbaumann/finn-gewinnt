---
id: 03
dependencies:
- 02
---

# Task 03: Einzelnen Dart erkennen

Aus gespeicherten Bildern vor und nach einem Einstich berechnet ein Befehl Feld, Punkte und Sicherheit des neuen Darts.

## References

* `design.md#ablauf`
* `design.md#einstichpunkt`
* `design.md#schnittstellen`
* `design.md#sicherheit-eines-treffers`
* `design.md#schnittpunkt-der-dartachsen`
* `tests/fixtures/throw-01/`

## Work

* [ ] Mit dem Nutzer mindestens 10 Einzelwürfe als Bildpaare aufnehmen und zugeschnitten unter `tests/fixtures/` ablegen: Double-Ring, Bull, eng steckende Darts, verschiedenes Licht
* [ ] `find_dart_axis` in `vision/dart_axis.py`: Differenzbild nur im Scheibenbereich, Schatten unterdrücken, Achse bestimmen
* [ ] `locate` in `vision/locate.py`: Linien schneiden, Ausreißer erkennen, fast parallele Linien abfangen
* [ ] Sicherheit nach den Startwerten im Design bestimmen
* [ ] Befehl in `cli.py`, der ein Bildpaar auswertet und die Achsen als Kontrollbild ausgibt

## Verification

* [ ] `locate` findet bei künstlichen Linien den bekannten Punkt, auch wenn eine von 3 Linien falsch ist
* [ ] Mindestens 9 von 10 aufgenommenen Einzelwürfen ergeben das richtige Feld
* [ ] Ein Dart, dessen Spitze in einer Kamera außerhalb des Bilds liegt, wird richtig erkannt
* [ ] Zuvor steckende Darts verändern das Ergebnis nicht
* [ ] Weniger als 2 brauchbare Kameras ergeben `unklar` und keine Punkte
* [ ] Die Auswertung dauert auf dem Mac unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
