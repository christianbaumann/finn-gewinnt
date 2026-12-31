---
id: 03
status: done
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

* [x] In cam3 von `real-beside-stuck-3` messen, welche Scheibchen die Linie verdrehen
  **Notiz:** 6 schmale Scheibchen hinter der breiten Stelle der Flights drehen sie von 95,1° auf 97,9°. Davor liegen 10, für den Vergleich verlangt `MIN_FRONT_SLICES` 11
* [x] Fehlschlagender Test für diese Ursache
* [x] Achsanpassung korrigieren. Möglichst bestehende Schwellwerte ersetzen statt neue ergänzen
  **Notiz:** Kein neuer Schwellwert: Ist vorn zu wenig für den Vergleich, enden Schaft und Barrel an der ersten breiten Stelle, sofern das Stück davor `MIN_LENGTH_PX` lang ist und in Dartrichtung liegt
* [x] Wird `real-beside-stuck-3` richtig: `xfail` entfernen. Sonst die Ursache dort berichtigen

## Verification

* [x] `real-beside-stuck-3` richtig, sonst `xfail` mit geprüfter Ursache
  **Notiz:** Mit Task 02 richtig: 13, 95,4 mm, "knapp". `xfail` entfernt. Einzeln reicht keiner der beiden Fixes
* [x] `real-tip-1` bis `-4` weiter richtig
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
  **Notiz:** 190, 69 und 86, 0 falsch "sicher", keine Änderung je Wurf
* [x] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
  **Notiz:** Erfüllt, einzeln und gemeinsam. Der Fix für Nr. 7 hat keine Reserve: Er entfällt mit 11 statt 10 Scheibchen Mindestlänge oder `MIN_FRONT_SLICES` 10
* [x] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
  **Notiz:** 41 Läufe über alle Würfe, danach 14 mit neuen Störungen: keine Änderung an den echten Würfen. Nr. 7 richtig in 33 von 40 gestörten Läufen, vorher in 4. Ohne die Mindestlänge wurde `turns-check2` 20261229-164802-029 Dart 2 falsch
* [x] Rechenzeit je Dart nicht spürbar höher
  **Notiz:** Median 167 statt 168 ms (58 Darts)
* [x] `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
  **Notiz:** auch unter Windows grün (Lauf 53042446328)
