---
id: 11
dependencies: []
---

# Task 11: Über den Scheibenrand hinaus suchen

Eine Kamera liefert auch dann eine Dartachse, wenn der Dart in ihrem Bild frei neben der Scheibe endet.

## References

* `design.md#suche-in-stufen`
* `design.md#weitere-messungen`
* `src/finn_gewinnt/vision/dart_axis.py`: `find_dart_axis`, `_dart_pixels`, `disc_mask`

## Work

* [x] Dritte Stufe in `find_dart_axis`: Scheibe um 10 px erweitert, nur wenn Wertung und ganze Scheibe nichts liefern
* [x] Rand als benannte Konstante
* [x] Tests in `tests/test_dart_axis.py`
* [x] Hinweis zu den Suchstufen in `CLAUDE.md` anpassen

## Verification

* [x] Ein Dart, der knapp außerhalb der Scheibe endet, ergibt eine Achse; weiter entfernte Bewegung nicht
  **Note:** `test_dart_ending_just_beside_the_board_is_found`, `test_movement_away_from_the_board_is_no_dart`
* [x] Ein Dart in der Wertung gewinnt gegen Bewegung am Scheibenrand
  **Note:** Testwürfe mit echter Hintergrundbewegung in `test_scene.py` und `test_cameras_check.py`; ad hoc mit künstlicher Bewegung 15 mm hinein
* [x] Neu gerechnet mit allen Kameras: mindestens 329 von 347 gespeicherten Würfen richtig, kein bisher richtiger wird falsch
  **Note:** ad hoc: 329/347, keiner neu falsch
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** volle Suite, `ruff check`, `ruff format --check`
