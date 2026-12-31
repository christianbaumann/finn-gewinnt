---
id: 03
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

* [ ] In der Simulation eine 180 werfen
* [ ] Der Nutzer hört die 2 Clips an; Schnittgrenzen bei Bedarf nachziehen (auch in `docs/ansagen.md`)

## Verification

* [ ] In der Simulation ist bei "Echte Aufnahme" ein echter Clip zu hören
* [ ] Der Nutzer hat die 2 Clips angehört und abgenommen
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün, Windows-Lauf grün
