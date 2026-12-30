---
id: 24
status: todo
dependencies:
- 23
---

# Task 24: Schaft statt Flights finden, auch bei Verdeckung

Die Achse folgt Schaft und Barrel, auch wenn die Flights das Bild des Darts beherrschen oder steckende Darts den Schaft teils decken.

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`: Ursachen, Stand der Daten
* `src/finn_gewinnt/vision/dart_axis.py`: `_dart_pixels`, `_toward_tip`, `change_mask`, `_belongs`
* `tests/test_dart_axis.py`, neu: `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* Feature-Dateien: keine

## Work

* [ ] Je Ursache (Flights statt Schaft, 7; Schaft verdeckt, 10) 1 bis 2 typische Fälle zugeschnitten und ohne Personen als Fixture, Test zeigt den Fehler
* [ ] Achsanpassung verbessern, je Ursache ein Commit
* [ ] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
* [ ] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
* [ ] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
