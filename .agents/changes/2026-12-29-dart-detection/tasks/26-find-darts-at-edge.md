---
id: 26
status: done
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

* [x] 1 bis 2 typische der 12 Fälle als Fixture, Test zeigt den Fehler
  **Note:** `tests/fixtures/synth-off-board-1` und `-2`, Bilder zweimal angesehen, keine Personen
* [x] Suche am Rand verbessern, ohne dass bewegter Hintergrund echte Darts verdrängt
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 338/347, keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 688 auf 692/720, wie echt unverändert, falsche "sichere" weiter 0. Rand 113 auf 117/120, übrige Fälle gleich
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Neu falsch: keiner. Neu richtig, alle Soll 0: referenz-schwierig 057 und 059, varianten-schwierig 051 und 052, je Dart 2
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** Rechnen im Median 0,12 s, höchstens 0,21 s, dazu 0,3 s Ruhe
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Die weitere Suche allein zeigte 3 falsche Felder statt "kein Treffer". Dagegen zählen Paare mit Schnittpunkt in der Wertung nicht, wenn eine Linie weiter als 30 mm neben der Scheibe endet. Der Wert liegt rund 1 mm unter der Kante.
* Fleckgrenze 120 px: nur 108 bis 121 px geben dasselbe Ergebnis.
* Bewegung neben der Scheibe: 2 künstliche Randdarts verdrängt in 870 Versuchen, echt keiner. Ohne neuen Dart erfindet `recognize` öfter Treffer, live erst ab 250 px Änderung in der Scheibe.
* Manuell offen: live Darts in den Zahlenring werfen, sich neben der Scheibe bewegen (auch beim Ziehen) und auf erfundene Treffer achten.
