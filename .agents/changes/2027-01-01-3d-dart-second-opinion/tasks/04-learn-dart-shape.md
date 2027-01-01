---
id: 04
status: open
dependencies:
- 01
---

# Task 04: Dartmaße aus bestätigten Würfen schätzen

**Ergebnis:** `estimate_shape` leitet aus bestätigten Würfen Dartmaße ab, die an anderen Würfen desselben Darts besser passen als das allgemeine Modell. Live nutzt sie noch nicht.

## References

* `design.md#dartmaße`
* `design.md#dartmaße-aus-bestätigten-würfen`
* `design.md#schnittstellen`
* Neu: `src/finn_gewinnt/vision/dart_shape.py`, `tests/test_dart_shape.py`
* Nur lesen: `vision/dart_fit.py` (`DartShape`, `fit_dart`), `storage.py` (`load_turn`)
* Daten: `data/turns*` im Haupt-Checkout, künstliche Würfe mit anderen Darts aus Task 01
* Feature-Dateien: keine

## Work

* [ ] Maße und Lage je Wurf gemeinsam anpassen, der Einstich muss im bestätigten Feld liegen. Korrigierte Punkte sind nur Klicks und taugen nicht als genauer Ort
* [ ] Nur plausible Maße zulassen, einzelne schlechte Würfe dürfen das Ergebnis nicht verziehen
* [ ] Zu wenige oder unbrauchbare Würfe: `start` unverändert zurück
* [ ] Messen, ab wie vielen Würfen es sich lohnt

## Verification

* [ ] Künstliche Darts mit bekannten Maßen: Abweichung je Maß als Notiz
* [ ] Gelernt an einem Teil der Aufnahmen, geprüft an anderen: weniger Widersprüche als mit `GENERIC_SHAPE`, nicht mehr "einig, aber falsch"
* [ ] Mindestzahl der Würfe als Notiz, sie wird Konstante
* [ ] Gemischte Würfe zweier Darts verschlechtern das Ergebnis nicht gegenüber `GENERIC_SHAPE`
* [ ] Rechenzeit für eine Aufnahme als Notiz, Task 05 entscheidet damit über den Hintergrund
* [ ] `test_dart_shape.py` und Ruff ohne Fehler
