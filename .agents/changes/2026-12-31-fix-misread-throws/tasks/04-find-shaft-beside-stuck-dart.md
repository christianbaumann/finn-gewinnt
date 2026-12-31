---
id: 04
status: done
dependencies:
- 02
---

# Task 04: Schaft neben einem steckenden Dart finden

**Ergebnis:** Steckt ein Dart dicht neben einem anderen, bestimmt sein Schaft die Achse und nicht der sichtbare Rest der Flights.

## References

* `design.md#korrektur`: Gruppe "Nachbar", Nr. 2, 3, 7
* `design.md#abnahme`
* `design.md#nicht-lösbare-fälle`
* `docs/genauigkeit.md`: "Schaft statt Flights", "Angestoßene Darts"
* `src/finn_gewinnt/vision/dart_axis.py`: `_without_stuck_darts`, `_dart_pixels`, `_with_fragments`
* `tests/test_dart_axis.py`, `tests/test_real.py` (nur die Zeilen zu `real-beside-stuck-*`)
* Überschneidung: Task 03 ändert andere Funktionen derselben Datei
* Feature-Dateien: keine

## Work

* [x] Je Wurf und Kamera klären, welche Schaftpixel nach dem Abziehen der steckenden Darts übrig bleiben
  **Note:** Nr. 2: cam3 folgte den Flügeln, das Stück Barrel davor blieb unbeachtet. Nr. 3: In cam2 reicht nur ein Rest von 150 px in die Scheibe. Nr. 7: cam3 etwa 6 px schief, auch ohne cam2 T13
* [x] Fehlschlagenden Test in `tests/test_dart_axis.py` für die gefundene Ursache
* [x] Auswahl der Dartpixel korrigieren, ohne Sonderregel je Wurf
  **Note:** Neu sind `_hides_shaft` (breiter Fleck ohne Schaft an der Spitze) und ein Rückfall, der erst läuft, wenn keine Suchweite etwas findet
* [x] `xfail` für gelöste `real-beside-stuck-*` entfernen, bei ungelösten die Ursache genauer angeben. Nr. 2 und 3 haben nur 2 Kameras und sind am unsichersten

## Verification

* [x] `real-beside-stuck-1` bis `-3` richtig, sonst `xfail` mit geprüfter Ursache
  **Note:** 1 und 2 richtig, 3 bleibt `xfail`: Achsanpassung, siehe Task 03
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 184, 69 und 85 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
  **Note:** 184, 69 und 86. Neu richtig: `turns-check2` 20261229-164241-017 Dart 3, neu falsch: keiner
* [x] `synth-pushed-dart-*`, `synth-hidden-shaft-*` und `synth-flights-*` weiter richtig
* [x] Leicht geänderte neue Schwellwerte kippen das Ergebnis nicht
  **Note:** ±20 % halten die Mindestzahl. Bei Breite 36 statt 30 geht der neu richtige Wurf wieder verloren
* [x] Ergebnis je Dart unter 1 s
  **Note:** höchstens 0,46 s
* [x] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
  **Note:** Mac und Windows
