---
id: 17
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

* [ ] Übliche Maße recherchieren, Quellen im Code nennen
* [ ] Eigenschaften aus dem Design als benannte Werte: Flightfarbe und -größe, Schaftlänge und -farbe, Barreldicke und -farbe
* [ ] Wiederholbare Auswahl, die jede Eigenschaft möglichst gleich oft trifft
* [ ] Eigenschaften eines `DartSpec` benennen, für die Auswertung in Task 20
* [ ] Tests

## Verification

* [ ] Bei 40 Varianten kommt jeder Wert jeder Eigenschaft mindestens 5-mal vor
* [ ] Alle Maße liegen in den recherchierten Spannen
* [ ] Gleicher Startwert ergibt gleiche Varianten
* [ ] Alle Tests und der Linter laufen fehlerfrei
