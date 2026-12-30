---
id: 27
status: done
dependencies:
- 23
---

# Task 27: Linie einer längs blickenden Kamera verwerfen

Schaut eine Kamera fast längs auf den Dart, ist ihre Linie ungenau. Widerspricht sie den beiden anderen, zählen diese.

## References

* `synthetic-throws.md#echte-würfe-entscheiden-über-änderungen`
* `synthetic-throws.md#keine-sonderbehandlung-je-darttyp`
* `synthetic-throws.md#ziele-je-problemfall`
* `docs/genauigkeit.md`
* `src/finn_gewinnt/vision/locate.py`, `src/finn_gewinnt/vision/calibration.py`: Kameraposition aus `_camera()`, `src/finn_gewinnt/vision/scene.py`: `recognize`
* `tests/test_locate.py`, `tests/test_synthetic.py`, `tests/fixtures/synth-*`
* Feature-Dateien: keine

## Work

* [x] 1 bis 2 typische der 4 Fälle als Fixture, Test zeigt den Fehler
  **Note:** `tests/fixtures/synth-lengthwise-1` und `-2`, Bilder zweimal angesehen, keine Personen
* [x] Dartachse in 3D aus zwei Linien und den Kamerapositionen, Winkel zur Blickrichtung der dritten Kamera
* [x] Unter dem Grenzwinkel und bei Widerspruch zählt das Paar, Treffer höchstens "knapp"; ändert sich das Feld nicht, bleibt der Status
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 338/347, keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 684 auf 688/720 (nur Referenz), wie echt unverändert, falsche "sichere" weiter 0. Geneigt 114 auf 117/120, Draht 116 auf 117/120
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Neu falsch: keiner. Neu richtig: referenz-schwierig 066 Dart 2 (4), 089 Dart 1 (11), 092 Dart 3 (18), 094 Dart 1 (8)
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** Median 0,43 s samt 0,3 s Ruhe, zusätzlich unter 0,1 ms je Kamera. Einzelne Ausreißer bis 1,3 s bei überlastetem Rechner, vorher ebenso
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Prototyp: 4 künstliche neu richtig, 0 neu falsch, echt unverändert. Grenzwinkel 10 bis 22 Grad ohne Verlust, ab 25 Grad 1 neu falsch. Geneigt 117/120.
* Fachlich gestützt: Ändert die Regel den Punkt, liegt er in 24 von 26 künstlichen Fällen näher am wahren Einstich. Der Gewinn bleibt klein, echt keiner.
* Bei `DIFF_THRESHOLD` 30 statt 28 kippt ein echter Wurf (turns-check 160407-010 Dart 1). Keine Sperre, sie wäre auf diesen Wurf zugeschnitten.
* `detect` und `tools/record.py` rechnen jetzt ebenfalls mit den Kameraorten.
