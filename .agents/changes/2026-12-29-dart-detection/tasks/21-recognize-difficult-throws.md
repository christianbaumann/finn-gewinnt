---
id: 21
status: todo
dependencies:
- 20
- 23
- 24
- 25
- 26
---

# Task 21: Schwierige Würfe und andere Darts besser erkennen

Die Erkennung trifft bei engen, verdeckten und randnahen Darts sowie bei anderen Dartsätzen öfter das richtige Feld. Die Ursachen beheben Tasks 23 bis 26 nacheinander, hier folgt die Abnahme.

## References

* `synthetic-throws.md#ziel`
* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#regressionstests-zugeschnitten`
* `src/finn_gewinnt/vision/dart_axis.py`, `src/finn_gewinnt/vision/locate.py`, je nach Ursache `scene.py`
* Neu: `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* `docs/genauigkeit.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] 5 bis 10 typische Fälle zugeschnitten und ohne Personen als Fixtures, samt denen aus Tasks 24 bis 26
* [ ] Fehlen Ziele: zuerst zerfallende Änderungen (wenig Kontrast) angehen, danach weitere Ursachen, bis alle erreicht sind. Je Ursache ein eigener Task
* [ ] Sind alle Ziele erreicht: Kontrollsatz einmal messen, nicht daran einstellen
* [ ] Nach jeder Änderung beide künstlichen Sätze und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [ ] Quoten vorher und nachher in `docs/genauigkeit.md`

## Verification

* [ ] Alle Ziele aus `synthetic-throws.md#ziele-je-problemfall` sind erreicht
* [ ] Kontrollsatz: je Fall nicht unter dem Startwert, höchstens 9 falsche "sichere", sonst mit dem Nutzer besprochen
* [ ] Wie echt verteilte Würfe: mindestens 95 % im Referenzsatz und bei den Varianten
* [ ] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig mit `evaluate`
* [ ] Kein falscher Treffer ist "sicher", weder echt noch künstlich
* [ ] Keine Einstellung und keine Sonderregel je Darttyp
* [ ] Ergebnis je Dart unter 1 s
* [ ] Alle Tests und der Linter laufen fehlerfrei
