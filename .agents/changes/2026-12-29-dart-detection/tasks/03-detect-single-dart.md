---
id: 03
dependencies:
- 02
---

# Task 03: Einzelnen Dart erkennen

Aus gespeicherten Bildern vor und nach einem Einstich berechnet ein Befehl Feld, Punkte und Sicherheit des neuen Darts.

## References

* `design.md#ablauf`
* `design.md#einstichpunkt`
* `design.md#schnittstellen`
* `design.md#sicherheit-eines-treffers`
* `design.md#schnittpunkt-der-dartachsen`
* `tests/fixtures/throw-01/`

## Work

* [x] Mit dem Nutzer mindestens 10 Einzelwürfe als Bildpaare aufnehmen und zugeschnitten unter `tests/fixtures/` ablegen: Double-Ring, Bull, eng steckende Darts, verschiedenes Licht
  **Note:** 12 Würfe in `tests/fixtures/dart-*`, aufgenommen mit `tools/record.py`
* [x] `find_dart_axis` in `vision/dart_axis.py`: Differenzbild nur im Scheibenbereich, Schatten unterdrücken, Achse bestimmen
  **Note:** Bilder mit über 25 % veränderter Scheibenfläche (Lichtsprung) ergeben keine Achse
* [x] `locate` in `vision/locate.py`: Linien schneiden, Ausreißer erkennen, fast parallele Linien abfangen
  **Note:** Ergänzung zum Design: Aus 3 Linien allein ist die falsche nicht erkennbar. Der zweite Linienpunkt ist deshalb das sichtbare Spitzenende; bei Widerspruch zählt das Paar mit dem Schnitt nächst den Spitzen. Fast parallele Linien zählen als knapp, wenn ihre Spitzenenden höchstens 4 mm auseinander liegen
* [x] Sicherheit nach den Startwerten im Design bestimmen
* [x] Befehl in `cli.py`, der ein Bildpaar auswertet und die Achsen als Kontrollbild ausgibt
  **Note:** `finn-gewinnt detect`

## Verification

* [x] `locate` findet bei künstlichen Linien den bekannten Punkt, auch wenn eine von 3 Linien falsch ist
  **Note:** `test_one_wrong_line_is_ignored`
* [x] Mindestens 9 von 10 aufgenommenen Einzelwürfen ergeben das richtige Feld
  **Note:** `test_recorded_throws_are_scored`, 12 von 12. Schwellwerte an 9 davon eingestellt, die Würfe 7 bis 9 kamen danach ohne Anpassung
* [x] Ein Dart, dessen Spitze in einer Kamera außerhalb des Bilds liegt, wird richtig erkannt
  **Note:** `test_dart_with_tip_at_image_edge_is_scored`, D15 aus `throw-01`, in cam3 Spitze am Bildrand
* [x] Zuvor steckende Darts verändern das Ergebnis nicht
  **Note:** `test_darts_already_in_board_do_not_change_result`
* [x] Weniger als 2 brauchbare Kameras ergeben `unklar` und keine Punkte
  **Note:** `test_without_two_usable_lines_there_is_no_hit`, `test_detect_scores_new_dart`
* [x] Die Auswertung dauert auf dem Mac unter 1 s
  **Note:** Ad hoc gemessen: 0,1 s für 3 Kameras auf `throw-01`
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 152 Tests, `ruff check`, `ruff format --check`
