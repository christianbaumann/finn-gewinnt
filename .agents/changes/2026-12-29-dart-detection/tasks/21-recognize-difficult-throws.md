---
id: 21
status: done
dependencies:
- 20
- 23
- 24
- 25
- 26
- 27
- 28
---

# Task 21: Schwierige Würfe und andere Darts besser erkennen

Die Erkennung trifft bei engen, verdeckten und randnahen Darts sowie bei anderen Dartsätzen öfter das richtige Feld. Die Ursachen beheben Tasks 23 bis 28, hier folgt die Abnahme.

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

* [x] 5 bis 10 typische Fälle zugeschnitten und ohne Personen als Fixtures, samt denen aus Tasks 24 bis 26
  **Note:** 11 Fälle, einer mehr als geplant, je Ursache 1 bis 2
* [x] Fehlen Ziele: weitere Ursachen angehen, bis alle erreicht sind. Je Ursache ein eigener Task
* [x] Sind alle Ziele erreicht: Kontrollsatz einmal messen, nicht daran einstellen
* [x] Nach jeder Änderung beide künstlichen Sätze und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [x] Quoten vorher und nachher in `docs/genauigkeit.md`

## Verification

* [x] Alle Ziele aus `synthetic-throws.md#ziele-je-problemfall` sind erreicht
  **Note:** eng 75/80, verdeckt 36/40, Rand 117/120, Draht 117/120, geneigt 118/120, angestoßen 36/40, wie echt 117 und 115/120, falsch "sicher" 0. eng ist nicht robust, siehe Task 28
* [x] Kontrollsatz: je Fall nicht unter dem Startwert, höchstens 9 falsche "sichere", sonst mit dem Nutzer besprochen
  **Note:** 3 falsche "sichere". "angestoßen" 29/40 statt 30/40, alle anderen Fälle gestiegen. Der Nutzer nimmt die Abweichung an (2026-12-31)
* [x] Wie echt verteilte Würfe: mindestens 95 % im Referenzsatz und bei den Varianten
* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig mit `evaluate`
  **Note:** 338/347
* [x] Kein falscher Treffer ist "sicher", weder echt noch künstlich
  **Note:** 0 echt und mit Startwert 1, im Kontrollsatz bleiben 3 (vorher 9)
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
* [x] Alle Tests und der Linter laufen fehlerfrei
