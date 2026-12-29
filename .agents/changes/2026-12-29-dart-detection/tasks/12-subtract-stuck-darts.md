---
id: 12
dependencies: []
---

# Task 12: Steckende Darts abziehen

Stößt ein neuer Dart einen steckenden an, wird trotzdem der neue erkannt. Live und `evaluate` rechnen dabei gleich.

## References

* `design.md#steckende-darts-abziehen`
* `design.md#leere-scheibe-je-aufnahme-speichern`
* `src/finn_gewinnt/vision/scene.py`: `recognize`, `Shot`, `Scene._new_dart`, `Scene._empties`
* `src/finn_gewinnt/vision/dart_axis.py`: `find_dart_axis`, `change_mask`
* `src/finn_gewinnt/storage.py`: `save_turn`, `load_turn`; `src/finn_gewinnt/accuracy.py`: `_throw`

## Work

* [x] `find_dart_axis` und `recognize` nehmen das Bild der leeren Scheibe und ziehen Pixel ab, auf denen vorher schon ein Dart war; ohne dieses Bild (`detect`, `tools/record.py`) bleibt das Verhalten gleich
* [x] `Scene` übergibt ihre leere Scheibe, `Shot` hält sie fest
* [x] `save_turn` speichert sie einmal je Aufnahme und nennt sie in `meta.json`
* [x] `evaluate` nutzt sie, bei alten Aufnahmen das Bild vor Dart 1
* [x] Tests in `tests/test_dart_axis.py`, `test_scene.py`, `test_storage.py`, `test_accuracy.py`
* [x] `README.md` (Inhalt der Aufnahmen, Speicherbedarf) und `CLAUDE.md` anpassen

## Verification

* [x] Bewegt sich ein steckender Dart beim Einstich mit, wird der neue erkannt
  **Note:** `test_new_dart_counts_although_it_bumps_a_stuck_one` (4 Würfe, alter Dart künstlich um 8 px versetzt)
* [x] Eine gespeicherte Aufnahme ergibt über `evaluate` dasselbe wie live, auch wenn beim Start noch Darts steckten ("Nächste Aufnahme")
  **Note:** `test_turn_started_with_stuck_darts_is_evaluated_like_live`, `test_saved_turn_replays_to_the_recognized_result`
* [x] Alte Aufnahmen ohne leere Scheibe bleiben auswertbar
  **Note:** `test_older_turn_uses_image_before_first_dart_as_empty_board`; ad hoc alle 3 Ordner ausgewertet
* [x] Langsame Helligkeitsänderung mit steckenden Darts verschlechtert die Erkennung nicht
  **Note:** `test_bump_is_ignored_after_light_changed_with_darts_in_board`
* [x] Zusammen mit Task 11, neu gerechnet mit allen Kameras: mindestens 333 von 347 Würfen richtig, kein falscher Treffer "sicher"
  **Note:** ad hoc: 333/347, 248 "sicher", keiner davon falsch
* [x] Ergebnis je Dart weiterhin unter 1 s
  **Note:** `evaluate`, Rechenzeit samt 0,3 s Ruhe
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 251 Tests, `ruff check`, `ruff format --check`
