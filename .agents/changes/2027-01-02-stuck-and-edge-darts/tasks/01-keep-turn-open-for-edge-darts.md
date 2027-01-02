---
id: 01
dependencies: []
---

# Task 01: Randdarts beenden die Aufnahme nicht

**Ergebnis:** Darts neben der Wertung lassen die Aufnahme offen, und ihr Ziehen zählt nicht als Wurf.

## References

* `design.md#ursachen`, `design.md#lösung`, `design.md#abnahme`
* `src/finn_gewinnt/vision/scene.py` (`_is_empty_again`, `_is_removal`, `_follow`)
* `tests/test_scene.py`, `tests/sequence.py`
* Nur lesen: `prototype/edge.py`
* Daten: `data/turns/20270101-182632-032`, daraus eine kleine Fixture, da die Bilder aus Git verschwinden
* Feature-Dateien: keine

## Work

* [ ] `edge.py` als fehlschlagenden Test in allen 6 Reihenfolgen nachbauen
* [ ] "Gezogen" verlangt zusätzlich, dass die Änderung zur leeren Scheibe zurückgeht
* [ ] Das nachgeführte Leerbild entfernt sich nicht vom ersten der Aufnahme
* [ ] Nach dem Ziehen gilt wieder ein frisches Leerbild

## Verification

* [ ] Alle 6 Reihenfolgen: kein `DartsPulled` vor dem Ziehen, kein Treffer durch das Ziehen
* [ ] Gezogene normale Darts beenden die Aufnahme wie heute, auch einzeln gezogen
* [ ] Langsam wechselndes Licht ohne Darts: kein Ereignis
* [ ] Neue Einstichlöcher verhindern das Ende der Aufnahme nicht
* [ ] Am Gerät: 5-mal 3 Darts neben die Wertung werfen und ziehen, keine falsche Aufnahme (manual testing required)
* [ ] `test_scene.py`, `test_session.py`, `test_cameras_check.py` und Ruff ohne Fehler
