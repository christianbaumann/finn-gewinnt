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

* [x] `Calibration.dart_direction(pixel)`: Einheitsvektor im Bild von der Spitze zu den Flights, aus der Homographie
* [x] `_dart_pixels`: Flecken mit unmöglicher Richtung geben keine Achse vor, Grenze als benannte Konstante (Kosinus 0,35)
* [x] `find_dart_axis`: Spitzenende aus der Richtung, Vergleich der Breiten entfernen, unmögliche Linie ergibt `None`; Signatur bleibt
* [x] Tests in `tests/test_calibration.py` und `tests/test_dart_axis.py`
* [x] Hinweis zu Richtung und Spitzenende in `CLAUDE.md`

## Verification

* [x] Die berechnete Richtung passt in allen 3 Kameras zu den aufgenommenen Würfen in `tests/fixtures/dart-*`
  **Note:** Verified via `test_dart_direction_fits_recorded_darts`, kleinster Kosinus 0,68 (dart-06, cam3)
* [x] Eine längliche Änderung quer zur möglichen Dartrichtung ergibt keine Achse
  **Note:** Verified via `test_change_across_possible_dart_direction_is_no_dart`
* [x] Liegt neben dem Dart eine größere Änderung mit unmöglicher Richtung, wird trotzdem der Dart gefunden
  **Note:** Verified via `test_dart_is_found_beside_larger_impossible_change`, `test_broken_shaft_is_found_beside_impossible_change`
* [x] Das Spitzenende stimmt auch, wenn die Flights nicht breiter als der Schaft erscheinen
  **Note:** Verified via `test_tip_is_found_when_flights_look_narrower_than_shaft`
* [x] Alle Testwürfe in `tests/fixtures/dart-*` bleiben richtig
  **Note:** Verified via alle 13 einzeln über `record.evaluate` (ad hoc), dazu `test_recorded_throws_are_scored`
* [x] 347 gespeicherte Würfe mit allen Kameras neu gerechnet (ad hoc): mindestens 336 richtig, kein bisher richtiger wird falsch, kein falscher Treffer "sicher"
  **Note:** Verified via Ad-hoc-Skript gegen den Stand davor: 333 -> 336, 3 neu richtig, 0 neu falsch, 0 falsch "sicher"
* [x] Ergebnis je Dart weiterhin unter 1 s
  **Note:** Verified via 347 Würfe nacheinander: Rechnen höchstens 0,28 s, mit 0,3 s Ruhe 0,58 s
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** Verified via 275 Tests, `ruff check`, `ruff format --check`
