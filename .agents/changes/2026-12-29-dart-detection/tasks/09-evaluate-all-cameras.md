---
id: 09
dependencies: []
---

# Task 09: Alle nicht verrutschten Kameras auswerten

Meldet eine Kamera einen neuen Dart, suchen alle nicht verrutschten Kameras seine Achse. Darts, die in einer Kamera über die Scheibe hinausragen, bekommen so eine dritte Linie.

## References

* `design.md#erste-messung`
* `design.md#alle-nicht-verrutschten-kameras-auswerten`
* `src/finn_gewinnt/vision/scene.py`: `Scene._evaluate`, `Scene._new_dart`, `Shot.changed`
* `src/finn_gewinnt/accuracy.py`: nutzt die gespeicherte Liste

## Work

* [x] `Shot.changed` enthält alle nicht verrutschten Kameras; die Schwelle `MIN_CHANGE_PX` entscheidet nur noch, ob etwas Neues da ist
* [x] Kommentare zu `Shot.changed` anpassen
* [x] Tests in `tests/test_scene.py` ergänzen

## Verification

* [x] Ein Dart, der in einer Kamera unter der Schwelle bleibt, wird auch mit ihr ausgewertet
  **Note:** `test_camera_without_change_inside_board_is_still_evaluated`
* [x] Eine verrutschte Kamera wird nicht ausgewertet
  **Note:** `test_moved_camera_is_not_evaluated`
* [x] Ohne Änderung über der Schwelle entsteht kein Treffer
  **Note:** `test_slow_brightness_change_is_no_hit`, `test_movement_outside_board_is_no_hit`
* [x] Wiedergabe über `evaluate` ergibt dasselbe wie live
  **Note:** `test_saved_turn_replays_to_the_recognized_result`
* [x] `evaluate` auf den alten Aufnahmen liefert unverändert 175/191
  **Note:** `uv run finn-gewinnt evaluate`
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** volle Suite, `ruff check`, `ruff format --check`
