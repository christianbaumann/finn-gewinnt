---
id: 28
status: done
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

* [x] 1 bis 2 typische Fälle als Fixture, Test zeigt den Fehler
  **Note:** `tests/fixtures/synth-low-contrast-1`, Bilder zweimal angesehen, keine Personen
* [x] Bei unter 3 Linien nur die Kameras ohne Achse mit niedrigerer Schwelle wiederholen; neuer Treffer höchstens "knapp", ohne neuen Treffer bleibt der alte
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 338/347 (alle Kameras 342), keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 692 auf 695/720, wie echt Referenz 117/120 unverändert, Varianten 113 auf 115/120, falsche "sichere" weiter 0. eng 75/80, geneigt 118/120
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Neu falsch: keiner. Neu richtig: referenz-schwierig 005 Dart 2, 081 Dart 2, 116 Dart 3; varianten-wie-echt 036 Dart 2, 037 Dart 1
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** CPU-Zeit mit zweiter Suche im Median 0,19 s, höchstens 0,37 s, dazu 0,3 s Ruhe
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Prototyp mit Schwelle 20 statt 28: 5 künstliche neu richtig, 0 neu falsch, echt unverändert. Stand vor Task 26 gemessen, danach neu messen.
* "eng" 75/80 hängt am Prototyp an einem einzigen Wurf (referenz-schwierig 005 Dart 2) und nur bei Schwelle 18 bis 22.
* Bewegung neben der Scheibe erzeugt mit der weiten Randsuche (Task 26) leichter Linien. Prüfen, dass die empfindlichere Suche das nicht verstärkt.
* "eng" 75/80 ist nicht robust: unter 7 Störungen im Mittel 74,1. "Varianten wie echt" ab 114 hält in 6 von 7.
* Schwelle 20: 21 und 22 machen einen echten Wurf falsch, 16 bis 19 künstliche. 23 wäre die vorsichtigere Wahl (weniger erfundene Treffer, weniger Gewinn).
* 1 falsches Feld statt "kein Treffer" (varianten-wie-echt 036 Dart 1), mit keiner geprüften Regel ohne Verlust vermeidbar.
* Blasse Bewegung neben der Scheibe ohne neuen Dart: bis zu 17 erfundene Treffer von 347, live in den Versuchen nie ausgelöst.
* `detect` und `tools/record.py` rufen jetzt `scene.recognize`, ohne leere Scheibe.
* Manuell offen: live kontrastarme Darts werfen, geführte Aufnahme mit `tools/record.py` probieren.
