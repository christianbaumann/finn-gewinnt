---
id: 13
dependencies: []
---

# Task 13: Dartrichtung aus der Kameralage prüfen

Linien, die ein steckender Dart nicht haben kann, verfälschen den Treffer nicht mehr. Das Spitzenende folgt aus der Kameralage statt aus der Breite der Flights.

## References

* `design.md#dartrichtung-prüfen`
* `design.md#mögliche-richtung-aus-der-homographie`
* `design.md#spitzenende-nur-aus-der-kameralage`
* `design.md#unmögliche-linien-verwerfen`
* `src/finn_gewinnt/vision/calibration.py`: `Calibration`
* `src/finn_gewinnt/vision/dart_axis.py`: `find_dart_axis`, `_dart_pixels`
* `tests/test_calibration.py`, `tests/test_dart_axis.py`
* `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `Calibration.dart_direction(pixel)`: Einheitsvektor im Bild von der Spitze zu den Flights, aus der Homographie
* [ ] `_dart_pixels`: Flecken mit unmöglicher Richtung geben keine Achse vor, Grenze als benannte Konstante (Kosinus 0,35)
* [ ] `find_dart_axis`: Spitzenende aus der Richtung, Vergleich der Breiten entfernen, unmögliche Linie ergibt `None`; Signatur bleibt
* [ ] Tests in `tests/test_calibration.py` und `tests/test_dart_axis.py`
* [ ] Hinweis zu Richtung und Spitzenende in `CLAUDE.md`

## Verification

* [ ] Die berechnete Richtung passt in allen 3 Kameras zu den aufgenommenen Würfen in `tests/fixtures/dart-*`
* [ ] Eine längliche Änderung quer zur möglichen Dartrichtung ergibt keine Achse
* [ ] Liegt neben dem Dart eine größere Änderung mit unmöglicher Richtung, wird trotzdem der Dart gefunden
* [ ] Das Spitzenende stimmt auch, wenn die Flights nicht breiter als der Schaft erscheinen
* [ ] Alle Testwürfe in `tests/fixtures/dart-*` bleiben richtig
* [ ] 347 gespeicherte Würfe mit allen Kameras neu gerechnet (ad hoc): mindestens 336 richtig, kein bisher richtiger wird falsch, kein falscher Treffer "sicher"
* [ ] Ergebnis je Dart weiterhin unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
