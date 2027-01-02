---
id: 04
dependencies:
- 02
---

# Task 04: Gesperrte Aufnahme beim Neukalibrieren offen halten

**Ergebnis:** Neukalibrieren wechselt nicht den Spieler, solange die Aufnahme gesperrt ist. Gespeicherte Bilder behalten ihre zugehörige Kalibrierung.

## References

* `design.md#ablauf`, `design.md#umsetzung`, `design.md#neukalibrieren-wertet-nicht`
* `src/finn_gewinnt/web/session.py` (`recalibrate`, `_save`, `_Record.lost`)
* neu `tests/test_hold_recalibration.py`
* `docs/bedienung.md` ("Neu kalibrieren")
* Feature-Dateien: keine

## Work

* [ ] `recalibrate` wertet eine gesperrte Aufnahme nicht, sie gilt danach als gezogen
* [ ] Die Aufnahme vor dem Wechsel der Kalibrierung speichern, danach wie bei `_Record.lost` nie mit neuer Kalibrierung überschreiben

## Verification

* [ ] Neukalibrieren während der Sperre: Spieler und Darts bleiben
* [ ] Korrektur danach wertet und wechselt
* [ ] Die gespeicherte `meta.json` der Aufnahme nennt weiter die alte Kalibrierung
* [ ] Ohne Sperre wertet Neukalibrieren wie bisher
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
