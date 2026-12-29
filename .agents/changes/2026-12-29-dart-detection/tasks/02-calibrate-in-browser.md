---
id: 02
dependencies:
- 01
---

# Task 02: Kameras im Browser kalibrieren

Kameras werden im Browser gewählt und mit 4 Klicks kalibriert. Ein Klick auf eine Stelle im Kamerabild zeigt danach Feld und Punkte.

## References

* `design.md#kalibrierung`
* `design.md#schnittstellen`
* `design.md#kalibrierung-mit-4-klicks-und-feinanpassung`
* `design.md#gespeicherte-bilder-zuschneiden`
* `kalibrierpunkte.png`
* `tests/fixtures/throw-01/`

## Work

* [ ] `score_at` in `domain/board.py` mit genormten Scheibenmaßen als benannten Konstanten, Maße an der echten Scheibe gegenprüfen
* [ ] `Calibration` in `vision/calibration.py`: Umrechnung aus 4 Punkten, danach Feinanpassung an die Drähte. Linsenverzerrung nur ausgleichen, wenn die Abweichung es erfordert
* [ ] FastAPI-Anwendung in `web/` mit Vorschau, Auswahl von 3 Kameras und Klickführung für Draht 20/1, 6/10, 3/19, 11/14
* [ ] Berechnete Feldgrenzen über das Kamerabild legen, Klick zeigt Feld und Punkte
* [ ] Kalibrierung und Referenzbild in `storage.py` speichern
* [ ] Zuschnitt auf die Scheibe mit Rand für gespeicherte Bilder, Versatz mitspeichern

## Verification

* [ ] `score_at` ist für alle 20 Felder, Single, Double, Triple, 25, Bull und außerhalb getestet, auch an den Grenzen
* [ ] Mit den 3 leeren Bildern aus `tests/fixtures/throw-01/` weichen sichtbare Drahtkreuzungen höchstens 2 mm von der Norm ab
* [ ] Klicks mit 5 px Fehler ergeben nach der Feinanpassung dieselben Feldgrenzen innerhalb von 1 mm
* [ ] Falsche Reihenfolge oder unbrauchbare Klicks werden abgelehnt und erklärt
* [ ] Von Hand: Feldgrenzen liegen bei allen 3 echten Kameras sichtbar auf den Drähten
* [ ] Alle Tests und der Linter laufen fehlerfrei
