---
id: 03
status: done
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

* [x] Je Wurf messen, wie weit Spitzenende und Richtung der Achse von der sichtbaren Spitze abweichen. Die Vermutung im Design ist nicht erprobt
  **Note:** Vermutung widerlegt: Nicht das Spitzenende, sondern die Richtung war falsch. Schmale Flightränder am hinteren Ende drehten die Linie
* [x] Fehlschlagenden Test in `tests/test_dart_axis.py` für die gefundene Ursache
* [x] Achsanpassung korrigieren, ohne Sonderregel je Wurf
  **Note:** `_shaft_slices` verwirft hintere Scheibchen, die mehr als 10 px neben der Linie der vorderen liegen
* [x] `xfail` für gelöste `real-tip-*` entfernen, bei ungelösten die Ursache genauer angeben

## Verification

* [x] `real-tip-1` bis `-4` richtig, sonst `xfail` mit geprüfter Ursache
  **Note:** alle 4 richtig, auch unter 22 künstlichen Störungen (`real-tip-4` 2 Fehler, sonst 0)
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 184, 69 und 85 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
  **Note:** 185, 69 und 86. Neu richtig: `turns` 20261229-151653-010 Dart 3, 20261229-152810-038 Dart 1. Neu falsch: 20261229-151749-012 Dart 3 (D20 wird 20, 0,5 mm neben dem Draht)
* [x] Leicht geänderte neue Schwellwerte kippen das Ergebnis nicht
  **Note:** ±20 % halten die Mindestzahl. Empfindlichster Wert ist `SHAFT_POSITION`, bei 0,504 kippt `real-tip-4`. Alle drei Werte sind an denselben Würfen gewählt, unabhängige Daten gibt es nicht
* [x] Ergebnis je Dart unter 1 s
  **Note:** höchstens 0,73 s unter Last
* [x] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
  **Note:** Mac und Windows
