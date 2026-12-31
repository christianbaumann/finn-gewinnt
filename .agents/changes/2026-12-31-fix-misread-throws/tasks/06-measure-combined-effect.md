---
id: 06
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

* [ ] `data/turns`, `turns-check` und `turns-check2` mit dem gemeinsamen Stand auswerten, die drei Läufe parallel
* [ ] Abschnitt in `docs/genauigkeit.md`: Änderungen, vorher und nachher, Grenzen der neuen Schwellwerte
* [ ] Sinkt ein Wert unter die Grenze: verursachende Korrektur bestimmen und dort nachbessern
* [ ] Liste der ungelösten Fehlwürfe mit Ursache an den Nutzer, vor dem PR

## Verification

* [ ] Mindestens 184 von 191, 69 von 70 und 85 von 86 richtig, kein falscher Treffer "sicher"
* [ ] Jeder der 8 Fehlwürfe ist richtig oder `xfail` mit Ursache, Doku und Tests stimmen überein
* [ ] Ergebnis je Dart unter 1 s
* [ ] Windows-Lauf in GitHub Actions auf dem Feature-Branch grün
