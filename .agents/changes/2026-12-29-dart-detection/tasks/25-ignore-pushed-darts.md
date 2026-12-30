---
id: 25
status: done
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

* [x] 1 bis 2 typische der 10 Fälle als Fixture, Test zeigt den Fehler
  **Note:** `tests/fixtures/synth-pushed-dart-1` und `-2`, Bilder zweimal angesehen, keine Personen
* [x] Bewegte steckende Darts vom neuen trennen
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 338/347, keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 682 auf 684/720 (Referenz 346 auf 345, Varianten 336 auf 339), wie echt unverändert 117 und 113/120, falsche "sichere" weiter 0
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Gegen den Stand nach Task 24:
    - referenz-schwierig: falsch 103 Dart 2 (D17, erkannt 17)
    - varianten-schwierig: richtig 101 Dart 2, 106 Dart 2, 107 Dart 3
    - echt: richtig turns 151336-005 Dart 3, turns-check2 164200-015 Dart 3
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** Rechenzeit höchstens 0,50 s, im Median 0,08 s mehr als vorher. Nur auf ausgelastetem Rechner gemessen
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Nur kleine Bewegungen werden abgezogen (bis 4 px neben dem steckenden Dart). Weiter bewegte Darts zählen mit, falsch bleiben referenz 103/2, varianten 104/3, 114/2 und 116/3.
* Der echte Gewinn ist robust (3 bis 5 px gleich, bei Störungen 20 neu richtig, 1 neu falsch in 3470 Versuchen), der künstliche liegt im Rauschen.
* Manuell offen: live einen steckenden Dart anstoßen.
