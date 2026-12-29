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

* [x] Treffer in `Turn` ändern, ergänzen und löschen, Abpraller als 0 erfassen
* [x] Korrektur in der Live-Seite per Klick auf Treffer oder Scheibe
* [x] Aufnahme in `storage.py` speichern: zugeschnittene Bilder vor und nach jedem Dart, erkanntes und bestätigtes Ergebnis, zugehörige Kalibrierung
  **Note:** Abweichung vom Design: Zuschnitt umfasst Scheibe **und** erkannte Dartpixel, damit die Wiedergabe wie live rechnet (Backlog-Punkt). Ein übersehener, von Hand ergänzter Dart bekommt die Bilder der nicht erkannten Änderung. Korrigieren nur, solange die Aufnahme läuft (Backlog)
* [x] Nur ausdrücklich bestätigte Aufnahmen als geprüft kennzeichnen

## Verification

* [x] Nach einer Korrektur stimmen Feld, Punkte und Summe sofort
  **Note:** `test_correction_and_bounce_update_the_turn`, im Browser `test_live_page_shows_darts_and_lost_connection`
* [x] Ein Abpraller lässt sich als 0 ergänzen
  **Note:** `test_correction_and_bounce_update_the_turn`, Knopf im Browsertest
* [x] Mehr als 3 Darts pro Aufnahme sind nicht möglich
  **Note:** `test_no_more_than_three_darts`
* [x] Erkanntes und korrigiertes Ergebnis bleiben beide erhalten
  **Note:** `test_saved_turn_replays_to_the_recognized_result`, `test_change_after_confirm_revokes_it_and_keeps_removed_dart`
* [x] Eine gespeicherte Aufnahme ergibt über `ReplaySource` dasselbe erkannte Ergebnis
  **Note:** `test_saved_turn_replays_to_the_recognized_result`; ad hoc an den ungeschnittenen `throw-01`-Bildern identische Achsen und Treffer
* [x] Gespeicherte Bilder sind zugeschnitten
  **Note:** `test_saved_turn_replays_to_the_recognized_result`, `test_turn_crop_covers_dart_pixels_beyond_the_board`
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 192 Tests, `ruff check`, `ruff format --check`
