---
id: 02
dependencies:
- 01
---

# Task 02: Achse folgt dem Barrel statt dem Flügelrand

**Ergebnis:** Verdeckt ein steckender Dart den Schaft, folgt die Achse den sichtbaren Barrel-Stücken, auch wenn der Flügelrand der größere Fleck ist.

## References

* `design.md#befund-nr-7-zwei-achsen-falsch`: cam2
* `design.md#lösung`: A
* `design.md#abnahme`
* `docs/genauigkeit.md`: "Schaft statt Flights", "Falsch gelesene Würfe"
* `src/finn_gewinnt/vision/dart_axis.py`: `_dart_pixels`, `_hides_shaft`, `_with_fragments`
* `tests/test_dart_axis.py`, Bilder aus `tests/fixtures/real-beside-stuck-3/`
* Überschneidung: Task 03 ändert `_shaft_slices` und `_fit` in derselben Datei
* Feature-Dateien: keine

## Work

* [ ] Klären, warum in cam2 die Barrel-Stücke gegen den Flügelrand verlieren
* [ ] Fehlschlagender Test: Achse in cam2 von `real-beside-stuck-3` läuft durch die sichtbare Spitze (von Hand abgelesen, etwa Bildpunkt 732, 423)
* [ ] Auswahl der Dartpixel korrigieren, ohne Sonderregel für diesen Wurf

## Verification

* [ ] Achse in cam2 von `real-beside-stuck-3` geht höchstens 3 mm an der sichtbaren Spitze vorbei. Das Feld darf hier noch T13 sein
* [ ] `real-beside-stuck-1` und `-2` weiter richtig, `synth-hidden-shaft-*`, `synth-flights-*` und `synth-pushed-dart-*` ebenso
* [ ] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
* [ ] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
* [ ] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
* [ ] Rechenzeit je Dart nicht spürbar höher
* [ ] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
