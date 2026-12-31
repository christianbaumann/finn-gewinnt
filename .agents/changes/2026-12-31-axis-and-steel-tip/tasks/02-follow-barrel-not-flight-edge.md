---
id: 02
status: done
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

* [x] Klären, warum in cam2 die Barrel-Stücke gegen den Flügelrand verlieren
  **Notiz:** Der Rand ist ein länglicher Fleck (2510 Pixel, 30° schräg zur Dartrichtung) und größer als die Barrel-Stücke (406 und 438). `_hides_shaft` greift nicht, weil er schmal ist
* [x] Fehlschlagender Test: Achse in cam2 von `real-beside-stuck-3` läuft durch die sichtbare Spitze (von Hand abgelesen, etwa Bildpunkt 732, 423)
* [x] Auswahl der Dartpixel korrigieren, ohne Sonderregel für diesen Wurf
  **Notiz:** `_barrel_ahead`: Liegt der Fleck schräg und vor ihm mindestens 2 Stücke in Dartrichtung, folgt die Achse ihnen. Allgemein formuliert, wirkt an echten Würfen bisher aber nur in Nr. 7, und der hat genau 2 solche Stücke

## Verification

* [x] Achse in cam2 von `real-beside-stuck-3` geht höchstens 3 mm an der sichtbaren Spitze vorbei. Das Feld darf hier noch T13 sein
  **Notiz:** 0,43 mm, vorher 30,2 mm. Feld noch T13
* [x] `real-beside-stuck-1` und `-2` weiter richtig, `synth-hidden-shaft-*`, `synth-flights-*` und `synth-pushed-dart-*` ebenso
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
  **Notiz:** 190, 69 und 86, 0 falsch "sicher", keine Änderung je Wurf
* [x] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
  **Notiz:** In Grad gerechnet (16 bis 24 statt 20) und mit 1 oder 3 Stücken erfüllt, bei 3 ist der Fix für Nr. 7 weg. 20 % auf den Kosinus sind 41°, dann `turns-check2` 85/86
* [x] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
  **Notiz:** 20 Verschiebungen und je 2 andere Störungen über alle Würfe, kein richtiger Wurf wird falsch. Die Bedingung "Stück liegt davor" ist nötig: ohne sie wird 15 zu T3 und 18 zu D18
* [x] Rechenzeit je Dart nicht spürbar höher
  **Notiz:** Median 0,252 statt 0,248 s, höchstens 0,435 statt 0,430 s
* [x] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
  **Notiz:** auch unter Windows grün (Lauf 53034633259)
