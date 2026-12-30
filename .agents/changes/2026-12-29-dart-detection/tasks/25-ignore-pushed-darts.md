---
id: 25
status: todo
dependencies:
- 24
---

# Task 25: Angestoßene Darts nicht mitzählen

Bewegt der neue Dart einen steckenden, bestimmt nur der neue die Achse.

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`: Ursachen, Stand der Daten
* `src/finn_gewinnt/vision/dart_axis.py`: `_without_stuck_darts`, `_dart_pixels`
* `design.md#steckende-darts-abziehen`
* `tests/test_dart_axis.py`, `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* Feature-Dateien: keine

## Work

* [ ] 1 bis 2 typische der 10 Fälle als Fixture, Test zeigt den Fehler
* [ ] Bewegte steckende Darts vom neuen trennen
* [ ] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
* [ ] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
* [ ] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
