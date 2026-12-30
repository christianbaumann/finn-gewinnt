---
id: 26
status: todo
dependencies:
- 25
---

# Task 26: Darts am Scheibenrand finden

Darts am Rand liefern eine Achse, auch wenn ihre Änderung die Scheibe kaum erreicht.

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`: Ursachen, Stand der Daten
* `src/finn_gewinnt/vision/dart_axis.py`: Suchziele in `find_dart_axis`
* `design.md#suche-in-stufen`
* `tests/test_dart_axis.py`, `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* Feature-Dateien: keine

## Work

* [ ] 1 bis 2 typische der 12 Fälle als Fixture, Test zeigt den Fehler
* [ ] Suche am Rand verbessern, ohne dass bewegter Hintergrund echte Darts verdrängt
* [ ] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
* [ ] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
* [ ] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
