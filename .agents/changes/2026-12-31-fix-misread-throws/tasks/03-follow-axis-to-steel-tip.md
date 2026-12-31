---
id: 03
dependencies:
- 02
---

# Task 03: Achse bis zur Stahlspitze

**Ergebnis:** Darts knapp neben dem Draht zählen im richtigen Feld, weil die Achse der sichtbaren Spitze folgt.

## References

* `design.md#korrektur`: Gruppe "Achse", Nr. 1, 4, 5, 8
* `design.md#abnahme`
* `design.md#nicht-lösbare-fälle`
* `docs/genauigkeit.md`: bisherige Änderungen und ihre Grenzen
* `src/finn_gewinnt/vision/dart_axis.py`: `_fit`, `_shaft_points`, `_slices`
* `tests/test_dart_axis.py`, `tests/test_real.py` (nur die Zeilen zu `real-tip-*`)
* Überschneidung: Task 04 ändert andere Funktionen derselben Datei
* Feature-Dateien: keine

## Work

* [ ] Je Wurf messen, wie weit Spitzenende und Richtung der Achse von der sichtbaren Spitze abweichen. Die Vermutung im Design ist nicht erprobt
* [ ] Fehlschlagenden Test in `tests/test_dart_axis.py` für die gefundene Ursache
* [ ] Achsanpassung korrigieren, ohne Sonderregel je Wurf
* [ ] `xfail` für gelöste `real-tip-*` entfernen, bei ungelösten die Ursache genauer angeben

## Verification

* [ ] `real-tip-1` bis `-4` richtig, sonst `xfail` mit geprüfter Ursache
* [ ] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 184, 69 und 85 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
* [ ] Leicht geänderte neue Schwellwerte kippen das Ergebnis nicht
* [ ] Ergebnis je Dart unter 1 s
* [ ] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
