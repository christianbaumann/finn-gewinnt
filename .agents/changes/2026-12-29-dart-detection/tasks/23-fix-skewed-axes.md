---
id: 23
status: done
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

* [x] Die 9 Fehler dieser Ursache und die 3 davon mit Status "sicher" nachstellen, Test mit Linien, der den Fehler zeigt
  **Note:** Alle 9 an den Linien nachgerechnet, 4 als Test in `tests/test_locate.py`
* [x] Auswahl der Linien in `locate` verbessern, Status "sicher" nur bei stimmigen Linien
* [x] Prüfen, ob die 2 Würfe mit zwei passenden Achsen, aber ohne Treffer dadurch lösbar sind
  **Note:** Beide gelöst, fast parallele Linien zählen jetzt bis 30 mm
* [x] Nach jeder Änderung beide künstlichen Sätze (Startwert 1) und die 347 echten Würfe neu auswerten. `data/` liegt nicht in Git: den Pfad zum Hauptordner übergeben. Den Kontrollsatz nicht auswerten, das macht Task 21

## Verification

* [x] Von den 347 echten Würfen ist keiner neu falsch, mindestens 333 richtig, kein falscher Treffer "sicher"
  **Note:** 333/347, keiner neu falsch, 0 falsche "sicher", unabhängig nachgemessen
* [x] Schwierige künstliche Würfe (Startwert 1, beide Sätze): Quote gestiegen; wie echt verteilte: je Satz nicht gesunken; falsche "sichere" nicht mehr geworden
  **Note:** schwierig 665 auf 670/720, wie echt Referenz 116/120 unverändert, Varianten 109 auf 110/120, falsche "sichere" 4 auf 0
* [x] Neu richtig und neu falsch je Satz als Notiz (`report.py --compare`)
  **Note:** Neu falsch: keiner. Neu richtig:
    - referenz-schwierig 050 Dart 2 (0), 099 Dart 2 (D3)
    - varianten-schwierig 026 Dart 2 (13), 055 Dart 1 (0), 115 Dart 3 (T20)
    - varianten-wie-echt 018 Dart 3 (1)
* [x] Keine Einstellung und keine Sonderregel je Darttyp
* [x] Ergebnis je Dart unter 1 s
  **Note:** Höchstens 0,55 s samt 0,3 s Ruhe, `locate` 0,03 ms
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Nur 2 der 9 Fehler "schiefe Achse" sind behoben. Schärfere Schwellen beheben weitere, machen aber echte Würfe falsch.
* "sicher" ist strenger: 31 richtige echte und 47 künstliche Treffer sind jetzt "knapp". Milder und ebenfalls ohne falsche "sichere": 1 mm statt 2 mm Grenzabstand plus Linienabstand (250 statt 204 echte "sicher"), an denselben Würfen abgelesen. Entscheidung beim Nutzer angefragt.
* Manuell offen: live beurteilen, ob das häufigere "knapp" stört.
