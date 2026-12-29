---
id: 18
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

* [ ] `accuracy.evaluate` nutzen, Ergebnisse über den Aufnahmenamen mit `synth` aus `meta.json` verbinden
* [ ] Quote und Fallzahl nach `part`, `case` und jedem Feld aus `spec`; Zahlenwerte in Gruppen
* [ ] Falsche Treffer mit Status "sicher" gesondert nennen
* [ ] Zwei Läufe vergleichen: neu richtig, neu falsch
* [ ] Tests mit selbst angelegten Aufnahmen aus `tests/fixtures/dart-*`

## Verification

* [ ] Bei Aufnahmen mit bekannten Fehlern stimmen Quote und Fallzahl je Gruppe
* [ ] Der Vergleich nennt genau die geänderten Würfe
* [ ] Aufnahmen ohne `synth` brechen die Auswertung nicht ab, sie laufen als eigene Gruppe
* [ ] `evaluate` liefert unverändert dieselbe Ausgabe
* [ ] Alle Tests und der Linter laufen fehlerfrei
