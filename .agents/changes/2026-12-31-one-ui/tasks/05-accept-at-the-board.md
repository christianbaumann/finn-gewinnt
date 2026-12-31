---
id: 05
status: blocked
dependencies:
- 02
- 04
---

# Task 05: Abnahme am Aufbau

**Ergebnis:** Start, Neukalibrierung und Moduswechsel sind mit Scheibe und Kameras geprüft. Von Hand, da echte Kameras nötig sind.

## References

* `design.md#tests`
* `docs/bedienung.md`
* Feature-Dateien: keine

## Work

* [ ] Erstkalibrierung bis Spielseite mit leerem Datenordner
* [ ] Im Spiel "alle" neu kalibrieren, weiterwerfen
* [ ] Zur Simulation und zurück wechseln
* [ ] Am Windows-Rechner `start` mit Kameras kurz prüfen

## Verification

* [ ] Treffer stimmen nach der Neukalibrierung
* [ ] Kameras öffnen nach jedem Wechsel ohne Neustart
* [ ] Mängel sind als Task oder im `backlog.md` festgehalten
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
