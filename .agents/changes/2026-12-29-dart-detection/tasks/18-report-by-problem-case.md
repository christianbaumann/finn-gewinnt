---
id: 18
status: done
dependencies: []
---

# Task 18: Quote je Problemfall und Darteigenschaft

Ein Befehl zeigt, bei welchen Problemfällen und Darteigenschaften die Erkennung versagt.

## References

* `synthetic-throws.md#schnittstellen`
* `synthetic-throws.md#würfe`
* Neu: `tools/synth/report.py`, `tests/test_synth_report.py`
* `src/finn_gewinnt/accuracy.py`: `evaluate`, `Throw` (nur lesen)
* `pyproject.toml`: `pythonpath` nur, falls Task 14 noch nicht gemergt ist
* Feature-Dateien: keine

## Work

* [x] `accuracy.evaluate` nutzen, Ergebnisse über den Aufnahmenamen mit `synth` aus `meta.json` verbinden
* [x] Quote und Fallzahl nach `part`, `case` und jedem Feld aus `spec`; Zahlenwerte in Gruppen
* [x] Falsche Treffer mit Status "sicher" gesondert nennen
* [x] Zwei Läufe vergleichen: neu richtig, neu falsch
* [x] Tests mit selbst angelegten Aufnahmen aus `tests/fixtures/dart-*`

## Verification

* [x] Bei Aufnahmen mit bekannten Fehlern stimmen Quote und Fallzahl je Gruppe
  **Note:** Verified via `test_share_and_count_per_part_case_and_property`, dazu 14 eigene Aufnahmen von Hand nachgerechnet
* [x] Der Vergleich nennt genau die geänderten Würfe
  **Note:** Verified via `test_comparison_names_exactly_the_changed_throws`. Ein Lauf wird mit `--save` abgelegt und mit `--compare` verglichen. Falsch zu anders falsch erscheint nicht
* [x] Aufnahmen ohne `synth` brechen die Auswertung nicht ab, sie laufen als eigene Gruppe
  **Note:** Gruppe "ohne synth", Versuch an `data/turns`
* [x] `evaluate` liefert unverändert dieselbe Ausgabe
  **Note:** Verified via `test_synth_does_not_change_evaluate`
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* `synth` gilt je Aufnahme: Zum Problemfall zählen alle 3 Darts, auch die nicht schwierigen. Das verwässert die Quote je Fall, bei den Zielen in Task 20 beachten.
