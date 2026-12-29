---
id: 05
dependencies:
- 04
---

# Task 05: Treffer korrigieren und speichern

Falsche oder fehlende Treffer lassen sich im Browser korrigieren. Bestätigte Aufnahmen werden als Testdaten gespeichert.

## References

* `design.md#handkorrektur-für-abpraller-und-fehler`
* `design.md#würfe-als-testdaten-speichern`
* `design.md#gespeicherte-bilder-zuschneiden`

## Work

* [ ] Treffer in `Turn` ändern, ergänzen und löschen, Abpraller als 0 erfassen
* [ ] Korrektur in der Live-Seite per Klick auf Treffer oder Scheibe
* [ ] Aufnahme in `storage.py` speichern: zugeschnittene Bilder vor und nach jedem Dart, erkanntes und bestätigtes Ergebnis, zugehörige Kalibrierung
* [ ] Nur ausdrücklich bestätigte Aufnahmen als geprüft kennzeichnen

## Verification

* [ ] Nach einer Korrektur stimmen Feld, Punkte und Summe sofort
* [ ] Ein Abpraller lässt sich als 0 ergänzen
* [ ] Mehr als 3 Darts pro Aufnahme sind nicht möglich
* [ ] Erkanntes und korrigiertes Ergebnis bleiben beide erhalten
* [ ] Eine gespeicherte Aufnahme ergibt über `ReplaySource` dasselbe erkannte Ergebnis
* [ ] Gespeicherte Bilder sind zugeschnitten
* [ ] Alle Tests und der Linter laufen fehlerfrei
