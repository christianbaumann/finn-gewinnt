---
id: 01
status: done
dependencies: []
---

# Task 01: Veränderte Pixel schneller finden

**Ergebnis:** Die Dauerlast und die Zeit je Dart sinken, jeder Dart wird gelesen wie vorher.

## References

* PR 1, Feature-Branch `2027-01-01-faster-detection`
* `design.md#messung`
* `design.md#opencv-und-threads`
* `src/finn_gewinnt/vision/dart_axis.py` (`change_mask`, `_parts`)
* `tests/test_dart_axis.py`
* Vorlage: `prototype/fast.py` (`change_mask`, `parts`)
* Nur lesen: `tools/synth/rebuild.py` und `tests/sequence.py` nutzen `change_mask`
* Daten: `data/turns*` im Haupt-Checkout
* Feature-Dateien: keine

## Work

* [x] Tests zuerst: Verhalten von `change_mask` (Schatten, Schwelle je Farbkanal) und `_parts` (Mindestgröße, Lage am Bildrand, ineinanderliegende Rechtecke) festhalten, soweit noch nicht abgedeckt
* [x] `change_mask`: größten Farbkanal mit OpenCV bestimmen, Signatur und Rückgabetyp bleiben
* [x] `_parts`: Fläche und Rechteck je Fleck aus `connectedComponentsWithStats`, Pixel nur darin suchen, Reihenfolge bleibt

## Verification

* [x] Alle 347 echten Darts: `Recognition` gleich wie mit dem alten Code (`prototype/fast.py` als Muster)
  * **Note:** 347 von 347 gleich, von zwei Agenten getrennt verglichen. Dazu `change_mask` und `_parts` einzeln an echten und künstlichen Bildern ohne Abweichung
* [x] `Scene.update` in Ruhe am Mac im Median unter 10 ms (vorher 37 ms)
  * **Note:** 5,2 bis 5,3 ms gegen 37,9 bis 40,6 ms, 3 Läufe abwechselnd
* [x] `test_dart_axis.py`, `test_scene.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_synth_rebuild.py` grün
  * **Note:** 221 Tests, `test_synth_rebuild.py` mit Gruppe synth
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** Mac und [Windows](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53131665679)
