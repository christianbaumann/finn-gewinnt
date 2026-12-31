---
id: 04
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

* [ ] Je Wurf und Kamera klären, welche Schaftpixel nach dem Abziehen der steckenden Darts übrig bleiben
* [ ] Fehlschlagenden Test in `tests/test_dart_axis.py` für die gefundene Ursache
* [ ] Auswahl der Dartpixel korrigieren, ohne Sonderregel je Wurf
* [ ] `xfail` für gelöste `real-beside-stuck-*` entfernen, bei ungelösten die Ursache genauer angeben. Nr. 2 und 3 haben nur 2 Kameras und sind am unsichersten

## Verification

* [ ] `real-beside-stuck-1` bis `-3` richtig, sonst `xfail` mit geprüfter Ursache
* [ ] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 184, 69 und 85 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
* [ ] `synth-pushed-dart-*`, `synth-hidden-shaft-*` und `synth-flights-*` weiter richtig
* [ ] Leicht geänderte neue Schwellwerte kippen das Ergebnis nicht
* [ ] Ergebnis je Dart unter 1 s
* [ ] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
