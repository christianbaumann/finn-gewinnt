---
id: 03
dependencies:
- 01
- 02
---

# Task 03: Zusammenspiel prüfen

**Ergebnis:** Die Spielseite spielt bei einer 180 die Clips, die der echte Server aus dem Ordner liefert.

## References

* `design.md#ablauf`
* `design.md#clips`
* `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [ ] Ein Browsertest mit echtem Ordner und echten Routen, ohne nachgestellte `/api/recordings`
* [ ] Mit den 2 Clips aus dem Haupt-Checkout in der Simulation eine 180 werfen
* [ ] Der Nutzer hört die 2 Clips an; Schnittgrenzen bei Bedarf nachziehen (nur in `data/`, Zeiten in `docs/ansagen.md`, falls dort genannt)

## Verification

* [ ] Der Test scheitert, wenn Pfad oder Antwortformat zwischen Server und Browser abweichen
* [ ] In der Simulation ist bei "Echte Aufnahme" ein echter Clip zu hören
* [ ] Der Nutzer hat die 2 Clips angehört und abgenommen
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün, Windows-Lauf grün
