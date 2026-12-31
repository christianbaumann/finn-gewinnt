---
id: 05
status: done
dependencies:
- 02
---

# Task 05: Kein Treffer, wenn sich nur ein steckender Dart bewegt

**Ergebnis:** Verschiebt ein Abpraller einen steckenden Dart, erscheint kein erfundener Treffer, sondern "nicht erkannt".

## References

* `design.md#korrektur`: Gruppe "bewegt", Nr. 6
* `design.md#nur-bewegter-dart`
* `design.md#abnahme`
* `src/finn_gewinnt/vision/scene.py`: `recognize`, `_new_dart`, `Unrecognized`
* `tests/test_scene.py`, `tests/sequence.py` (`bumped`), `tests/test_real.py` (nur die Zeile zu `real-moved-only-1`)
* `docs/bedienung.md`, falls sich der Ablauf für den Nutzer ändert
* Feature-Dateien: keine

## Work

* [x] Fehlschlagende Tests: `recognize` liefert für `real-moved-only-1` weder Treffer noch Achsen, `Scene` meldet `Unrecognized`
* [x] Regel in `recognize`, die einen nur bewegten steckenden Dart von einem neuen unterscheidet. `dart_axis.py` möglichst nicht ändern (Tasks 03 und 04)
  **Note:** `_only_moved`: neu belegte Fläche unter dem 1,4-Fachen der frei gewordenen (ab 500 px). Gerückte Darts 1,0, kleinster echter neuer Dart 2,07
* [x] `xfail` für `real-moved-only-1` entfernen

## Verification

* [x] `real-moved-only-1`: kein Treffer. Die Aufnahme läuft weiter, das Ziehen der Darts beendet sie
  **Note:** `test_real.py` und `test_scene.py`
* [x] Ein neuer Dart, der einen steckenden anstößt, zählt weiter (`test_new_dart_counts_although_it_bumps_a_stuck_one`, `synth-pushed-dart-*`)
  **Note:** Grenze: Werden steckende Darts sehr weit verschoben (künstlich ab etwa 15 px) oder fallen heraus, kann der neue unerkannt bleiben. Bei echten Würfen 0 Fälle
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 184, 69 und 85 richtig, kein falscher Treffer "sicher"
  **Note:** 184, 69 und 85, kein Wurf anders als vorher
* [x] Kein echter Wurf wird durch die Regel neu zu "nicht erkannt"
* [x] `test_scene.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_session.py` und Ruff ohne Fehler
  **Note:** Mac und Windows
