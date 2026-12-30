---
id: 24
status: done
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

* [x] Je Ursache (Flights statt Schaft, 7; Schaft verdeckt, 10) 1 bis 2 typische Fälle zugeschnitten und ohne Personen als Fixture, Test zeigt den Fehler
  **Note:** 4 Fälle `tests/fixtures/synth-*`, scheitern ohne die Änderung. Die beiden "flights" zeigen Linien, die Flights mitziehen, nicht den Blick längs auf den Dart. Alle Bilder zweimal angesehen, keine Personen
* [x] Achsanpassung verbessern, je Ursache ein Commit
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 336/347, keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 670 auf 682/720, wie echt Referenz 116 auf 117/120, Varianten 110 auf 113/120, falsche "sichere" weiter 0
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Gegen den Stand nach Task 23, Aufnahme/Dart:
    - referenz-schwierig: richtig 006/3, 007/3, 012/3, 017/2, 018/3, 027/3, 064/2, 068/3, 102/3, 115/3, 119/2; falsch 066/2
    - varianten-schwierig: richtig 036/2, 036/3, 067/2, 102/2, 115/2; falsch 036/1, 038/2, 101/2
    - referenz-wie-echt: richtig 013/2
    - varianten-wie-echt: richtig 007/2, 026/1, 034/2
    - echt: richtig turns-check 007/3, turns-check2 011/2 und 029/2
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** Rechnen im Median 0,09 s, höchstens 0,42 s unter Fremdlast, dazu 0,3 s Ruhe
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Je Problemfall jetzt: eng 74/80, verdeckt 36/40, Rand 113/120, Draht 116/120, geneigt 114/120, angestoßen 34/40.
* Nicht gelöst: Alle 7 Fehler mit Blick längs auf den Dart. Linien auf einem Flügel zu verwerfen, macht echte Würfe falsch.
* Nah an einer Kante: `MIN_WIDE_POSITION` 0,6 (ab 0,63 ein echter Wurf neu falsch), `CONSENSUS_PX` 2,5 (ab 2,75 ein falscher "sicher"). Bei gestörten Bildern bleibt der Gewinn: +2 bis +5 echte in 10 Versuchen (gemessen vor der letzten Nachbesserung).
* Kandidat für zerfallende Änderungen: `MIN_PART_PX` 60 statt 120, aber 2 echte neu falsch.
* Manuell offen: live mit Kameras, Gegenprobe mit neuen Würfen.
