---
id: 15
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

* [ ] `camera.py`: Brennweite, Hauptpunkt und Lage je Kamera aus der Homographie
* [ ] Brennweite und vertikalen Hauptpunkt an den aus der Scheibe ragenden echten Darts bestimmen
* [ ] `compose.py`: `render_throw`, Scheibe nur als Schattenfänger, mehrere Darts verdecken und beschatten sich
* [ ] Licht, Schärfe und Rauschen an das Foto anpassen, Rauschen je Bild verschieden
* [ ] Tests

## Verification

* [ ] Punkte der Scheibenebene weichen von `Calibration.project` höchstens 0,5 px ab
* [ ] Die Achse nachgebauter Darts aus `tests/fixtures/dart-*` liegt in allen 3 Bildern sichtbar auf der des echten, Abweichung als Notiz
* [ ] `recognize` findet einen einzelnen künstlichen Dart in mehreren Feldern im richtigen Feld
* [ ] Ohne Dart bleibt das Foto bis auf das Rauschen unverändert und `recognize` findet keinen Dart
* [ ] Alle Tests und der Linter laufen fehlerfrei
