---
id: 06
status: done
dependencies:
- 03
- 04
- 05
---

# Task 06: Gesamtwirkung messen

**Ergebnis:** Die Doku belegt, was die drei Korrekturen zusammen an echten Würfen bewirken und welche Fehlwürfe offen bleiben.

## References

* `design.md#abnahme`
* `design.md#nicht-lösbare-fälle`
* `docs/genauigkeit.md`: neuer Abschnitt am Ende
* `CLAUDE.md`: Hinweise zur Erkennung, falls sich Regeln geändert haben
* `tests/test_real.py`: verbliebene `xfail`
* Feature-Dateien: keine

## Work

* [x] `data/turns`, `turns-check` und `turns-check2` mit dem gemeinsamen Stand auswerten, die drei Läufe parallel
* [x] Abschnitt in `docs/genauigkeit.md`: Änderungen, vorher und nachher, Grenzen der neuen Schwellwerte
* [x] Sinkt ein Wert unter die Grenze: verursachende Korrektur bestimmen und dort nachbessern
  **Note:** nicht nötig
* [x] Liste der ungelösten Fehlwürfe mit Ursache an den Nutzer, vor dem PR

## Verification

* [x] Mindestens 184 von 191, 69 von 70 und 85 von 86 richtig, kein falscher Treffer "sicher"
  **Note:** 185, 69 und 86, kein falscher Treffer "sicher"
* [x] Jeder der 8 Fehlwürfe ist richtig oder `xfail` mit Ursache, Doku und Tests stimmen überein
  **Note:** 7 richtig, `real-beside-stuck-3` bleibt `xfail`
* [x] Ergebnis je Dart unter 1 s
  **Note:** langsamster Dart 0,71 s samt 0,3 s Ruhe
* [x] Windows-Lauf in GitHub Actions auf dem Feature-Branch grün
  **Note:** relevante Testdateien, die ganze Suite läuft im PR
