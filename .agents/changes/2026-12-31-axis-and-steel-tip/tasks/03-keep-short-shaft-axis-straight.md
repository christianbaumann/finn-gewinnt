---
id: 03
dependencies:
- 01
---

# Task 03: Flights verdrehen die Achse bei kurzem Schaft nicht

**Ergebnis:** Ist nur ein kurzes Stück Schaft zu sehen, bestimmen Schaft und Barrel die Richtung und nicht die Flights dahinter.

## References

* `design.md#befund-nr-7-zwei-achsen-falsch`: cam3
* `design.md#lösung`: A
* `design.md#abnahme`
* `design.md#nicht-robust-lösbar`
* `docs/genauigkeit.md`: "Falsch gelesene Würfe", Grenzen von `SHAFT_POSITION`
* `src/finn_gewinnt/vision/dart_axis.py`: `_shaft_slices`, `_fit`
* `tests/test_dart_axis.py`, `tests/test_real.py` (Eintrag `real-beside-stuck-3`)
* Überschneidung: Task 02 ändert `_dart_pixels` in derselben Datei
* Feature-Dateien: keine

## Work

* [ ] In cam3 von `real-beside-stuck-3` messen, welche Scheibchen die Linie verdrehen
* [ ] Fehlschlagender Test für diese Ursache
* [ ] Achsanpassung korrigieren. Möglichst bestehende Schwellwerte ersetzen statt neue ergänzen
* [ ] Wird `real-beside-stuck-3` richtig: `xfail` entfernen. Sonst die Ursache dort berichtigen

## Verification

* [ ] `real-beside-stuck-3` richtig, sonst `xfail` mit geprüfter Ursache
* [ ] `real-tip-1` bis `-4` weiter richtig
* [ ] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
* [ ] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
* [ ] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
* [ ] Rechenzeit je Dart nicht spürbar höher
* [ ] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
