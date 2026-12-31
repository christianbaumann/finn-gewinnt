---
id: 03
status: done
dependencies:
- 01
- 02
---

# Task 03: Zusammenspiel prüfen

**Ergebnis:** In der laufenden Anwendung ist bei einer 180 eine echte Aufnahme zu hören.

## References

* `design.md#ablauf`
* `design.md#clips`
* Feature-Dateien: keine

## Work

* [x] In der Simulation eine 180 werfen
* [x] Der Nutzer hört die 2 Clips an; Schnittgrenzen bei Bedarf nachziehen (Datei im Repo ersetzen)

## Verification

* [ ] In der Simulation ist bei "Echte Aufnahme" ein echter Clip zu hören (manual testing required)
* [x] Der Nutzer hat die 2 Clips angehört und abgenommen
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün, Windows-Lauf grün

**Notes:** Nutzer hat beide Dateien angehört und abgenommen (2026-12-31). Die 180 wirft der Browsertest `test_recorded_180_plays_the_shipped_clip`, die Auslieferung ohne Bildquelle prüft `test_every_listed_recording_is_served`; in der laufenden Simulation gehört hat sie niemand.
