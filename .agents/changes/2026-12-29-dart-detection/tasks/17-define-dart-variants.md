---
id: 17
status: done
dependencies:
- 14
---

# Task 17: Übliche Dartvarianten festlegen

Künstliche Würfe decken die üblichen Steeldarts gezielt ab, nicht nur den Referenzdart.

## References

* `synthetic-throws.md#dartmodell`
* `synthetic-throws.md#beliebige-darts-sind-ein-gleichwertiges-ziel`
* Neu: `tools/synth/variants.py`, `tests/test_synth_variants.py`
* `tools/synth/model.py`: `DartSpec` (nur lesen)
* Feature-Dateien: keine

## Work

* [x] Übliche Maße recherchieren, Quellen im Code nennen
* [x] Eigenschaften aus dem Design als benannte Werte: Flightfarbe und -größe, Schaftlänge und -farbe, Barreldicke und -farbe
* [x] Wiederholbare Auswahl, die jede Eigenschaft möglichst gleich oft trifft
* [x] Eigenschaften eines `DartSpec` benennen, für die Auswertung in Task 20
* [x] Tests

## Verification

* [x] Bei 40 Varianten kommt jeder Wert jeder Eigenschaft mindestens 5-mal vor
  **Note:** Verified via `tests/test_synth_variants.py` und 1000 Startwerte: Flightfarben je 8, übrige Werte je 20
* [x] Alle Maße liegen in den recherchierten Spannen
  **Note:** Verified via `test_measures_stay_within_researched_spans`. Quellen sind Ratgeber- und Händlerseiten, Herstellerseiten ließen sich nicht abrufen. Spitze, Schaftdicke und Rillen sind vom Referenzdart geschätzt
* [x] Gleicher Startwert ergibt gleiche Varianten
* [x] Alle Tests und der Linter laufen fehlerfrei
