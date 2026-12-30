---
id: 23
status: todo
dependencies:
- 20
---

# Task 23: Schiefe Achsen aussortieren

Zieht eine einzelne schiefe Achse den Einstich ins falsche Feld, entscheiden die beiden passenden, und der Treffer gilt nicht als "sicher".

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`: Ursachen, Stand der Daten
* `src/finn_gewinnt/vision/locate.py`, `tests/test_locate.py`
* Feature-Dateien: keine

## Work

* [ ] Die 9 Fehler dieser Ursache und die 3 davon mit Status "sicher" nachstellen, Test mit Linien, der den Fehler zeigt
* [ ] Auswahl der Linien in `locate` verbessern, Status "sicher" nur bei stimmigen Linien
* [ ] Prüfen, ob die 2 Würfe mit zwei passenden Achsen, aber ohne Treffer dadurch lösbar sind
* [ ] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
* [ ] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
* [ ] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
