---
id: 28
status: todo
dependencies:
- 26
- 27
---

# Task 28: Fehlende Achsen mit empfindlicherer Suche nachholen

Liefert eine Kamera wegen geringen Kontrasts keine Achse, sucht die Erkennung dort noch einmal empfindlicher.

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`
* `src/finn_gewinnt/vision/scene.py`: `recognize`, `src/finn_gewinnt/vision/dart_axis.py`: `change_mask`, `find_dart_axis`
* `tests/test_scene.py`, `tests/test_dart_axis.py`, `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* Feature-Dateien: keine

## Work

* [ ] 1 bis 2 typische Fälle als Fixture, Test zeigt den Fehler
* [ ] Bei unter 3 Linien nur die Kameras ohne Achse mit niedrigerer Schwelle wiederholen; neuer Treffer höchstens "knapp", ohne neuen Treffer bleibt der alte
* [ ] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
* [ ] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
* [ ] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Prototyp mit Schwelle 20 statt 28: 5 künstliche neu richtig, 0 neu falsch, echt unverändert. Stand vor Task 26 gemessen, danach neu messen.
* "eng" 75/80 hängt am Prototyp an einem einzigen Wurf (referenz-schwierig 005 Dart 2) und nur bei Schwelle 18 bis 22.
* Bewegung neben der Scheibe erzeugt mit der weiten Randsuche (Task 26) leichter Linien. Prüfen, dass die empfindlichere Suche das nicht verstärkt.
