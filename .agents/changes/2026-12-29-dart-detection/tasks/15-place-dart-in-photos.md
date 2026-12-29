---
id: 15
status: done
dependencies:
- 14
---

# Task 15: Dart in die Kamerafotos setzen

Ein Dart mit bekanntem Einstich steckt samt Schatten lagerichtig in den Fotos aller 3 Kameras.

## References

* `synthetic-throws.md#bildaufbau`
* `synthetic-throws.md#kameralage`
* `synthetic-throws.md#schnittstellen`
* Neu: `tools/synth/camera.py`, `tools/synth/compose.py`, `tests/test_synth_camera.py`, `tests/test_synth_compose.py`
* `src/finn_gewinnt/vision/calibration.py`: `Calibration` (nur lesen)
* `src/finn_gewinnt/vision/scene.py`: `recognize` (nur lesen)
* `tests/fixtures/dart-*`, `tests/fixtures/throw-01/`
* Feature-Dateien: keine

## Work

* [x] `camera.py`: Brennweite, Hauptpunkt und Lage je Kamera aus der Homographie
* [x] Brennweite und vertikalen Hauptpunkt an den aus der Scheibe ragenden echten Darts bestimmen
* [x] `compose.py`: `render_throw`, Scheibe nur als Schattenfänger, mehrere Darts verdecken und beschatten sich
* [x] Licht, Schärfe und Rauschen an das Foto anpassen, Rauschen je Bild verschieden
* [x] Tests

## Verification

* [x] Punkte der Scheibenebene weichen von `Calibration.project` höchstens 0,5 px ab
  **Note:** Verified via `tests/test_synth_camera.py` und 2-mm-Raster über alle 9 Kalibrierungen: 0,000 px
* [x] Die Achse nachgebauter Darts aus `tests/fixtures/dart-*` liegt in allen 3 Bildern sichtbar auf der des echten, Abweichung als Notiz
  **Note:** 38 Achsen: Median 0,5 Grad und 0,8 px, 90 % unter 1,7 Grad und 2,7 px. Ausreißer dart-01 cam3 (19,9 Grad) und dart-12 cam1 (16,6 Grad): Kamera schaut längs auf die Flights, dort ist die erkannte Achse des echten Darts schief. Beim Nachbau des Umsetzers wird dart-01 als 20 statt D20 erkannt, bei dem des Prüfers richtig
* [x] `recognize` findet einen einzelnen künstlichen Dart in mehreren Feldern im richtigen Feld
  **Note:** Verified via `tests/test_synth_compose.py`, dazu 12 Aufnahmen mit je 3 Darts: 36 von 36 richtig
* [x] Ohne Dart bleibt das Foto bis auf das Rauschen unverändert und `recognize` findet keinen Dart
  **Note:** Verified via `tests/test_synth_compose.py`
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Renderzeit je Wurf mit 3 Kameras: 0,6 s (1 Dart) bis 1,8 s (3 Darts)
* Nur `scalar_rgb`: `metal_ad_rgb` ist schneller, liefert bei gleichem Startwert aber nicht immer gleiche Bilder
* Sichtbar anders als echt: Barrel ohne Glanz und blaue Ringe, Schaft nicht ganz schwarz, Adern gleichmäßiger
* Rauschen der Differenz vorher/nachher: robust 4,45 statt 2,97 Graustufen, weit unter der Schwelle der Erkennung (28)
