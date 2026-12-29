---
id: 06
dependencies:
- 02
---

# Task 06: Neustart und verrutschte Kamera

Nach einem Neustart ist keine neue Kalibrierung nötig. Bewegt sich eine Kamera, warnt die Software, statt falsch zu zählen.

## References

* `design.md#kamera-zuordnung-über-referenzbilder`
* `design.md#warnung-bei-verrutschter-kamera`

## Work

* [x] Kameras beim Start anhand der Referenzbilder den gespeicherten Kalibrierungen zuordnen
* [x] Bei unklarer Zuordnung zur Auswahl von Hand führen
* [x] Bewegungsprüfung in `vision/calibration.py` anhand fester Scheibenmerkmale, nur bei ruhiger Szene
* [x] Warnung im Browser mit direktem Weg zur Neukalibrierung der betroffenen Kamera
  **Note:** Ergänzung zum Design: verrutschte Kamera wird nicht ausgewertet. Verschiebung warnt sofort, Verdeckung erst nach 5 s; unter 2 Kameras keine Erkennung

## Verification

* [x] Vertauschte Reihenfolge der 3 Kameras wird in allen 6 Varianten richtig zugeordnet
  **Note:** `test_swapped_cameras_are_assigned`; echte Kameras mit vertauschten IDs
* [x] Eine Bildverschiebung um 10 px löst die Warnung für die richtige Kamera aus
  **Note:** `test_shifted_image_counts_as_moved`, `test_moved_camera_is_reported_and_not_evaluated`, Browsertest; echte Kameras mit verschobenem Kalibrierbild
* [x] Steckende Darts, eine Hand oder anderes Licht lösen keine Warnung aus
  **Note:** `test_darts_hand_and_light_are_no_movement`, `test_obstruction_counts_as_movement_only_when_it_stays` (aufgenommene und gemalte Bilder, echte Szene siehe unten)
* [x] Nicht passende Bilder führen zur Auswahl von Hand, nicht zu einer falschen Zuordnung
  **Note:** `test_unsuitable_images_are_not_assigned`, `test_unclear_cameras_are_chosen_by_hand`, `test_choosing_cameras_by_hand_ends_the_selection_server`; echte Kameras mit schwarzem Kalibrierbild
* [ ] (manual testing required) Von Hand: Neustart nach Umstecken der USB-Kameras funktioniert ohne neue Klicks
  **Note:** Mit den übrigen Handprüfungen ins `backlog.md` übernommen
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 227 Tests, `ruff check`, `ruff format --check`
