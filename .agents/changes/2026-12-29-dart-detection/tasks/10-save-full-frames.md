---
id: 10
dependencies: []
---

# Task 10: Aufnahmen mit vollem Bild speichern

Gespeicherte Aufnahmen enthalten je Kamera das Bild in 1280x720, damit sich auch Fehler von Kameras ohne Dartachse nachstellen lassen.

## References

* `design.md#aufnahmen-mit-vollem-bild-speichern`
* `src/finn_gewinnt/storage.py`: `save_turn`, `save_frames`, `_crop_box`
* `src/finn_gewinnt/vision/scene.py`, `vision/dart_axis.py`: `boxes`, `Box`

## Work

* [x] `save_turn` speichert ungeschnitten, `board_to_image` bleibt in `meta.json`
* [x] Ungenutzten Code entfernen: `include` in `save_frames`/`_crop_box`, `Shot.boxes`, `Recognition.boxes`, `Box`
* [x] Kalibrierbilder, `snapshot` und `tools/record.py` bleiben unverändert
* [x] Tests in `tests/test_storage.py` anpassen
* [x] `README.md` und `CLAUDE.md` anpassen (Zuschnitt)

## Verification

* [x] Gespeicherte Bilder einer Aufnahme sind unverändert 1280x720
  **Note:** `test_turn_keeps_full_images`; ad hoc über `LiveSession`
* [x] `ReplaySource` liefert für neue und alte (zugeschnittene) Aufnahmen Bilder; `evaluate` liest beide
  **Note:** ad hoc: neue Aufnahme 3/3, alte unverändert 175/191
* [x] Eine gespeicherte Aufnahme ergibt dasselbe Ergebnis wie live
  **Note:** `test_saved_turn_is_recognized_like_the_live_images`, `test_saved_turn_replays_to_the_recognized_result`
* [x] Kalibrierbilder sind weiterhin zugeschnitten
  **Note:** `test_saved_calibration_is_cropped_and_reusable`
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 239 Tests, `ruff check`, `ruff format --check`
