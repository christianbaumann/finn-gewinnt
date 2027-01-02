---
id: 07
status: open
dependencies: []
---

# Task 07: Soll je Ereignis festhalten

**Ergebnis:** `evaluate` wertet Doppelwürfe und verschobene Korrekturen richtig. Typische Fehlwürfe vom 2027-01-01 sind als Testfälle gesichert.

## References

* `design.md#testdaten`, `design.md#würfe-vom-2027-01-01`
* `src/finn_gewinnt/accuracy.py` (`Throw`, `evaluate`), `src/finn_gewinnt/storage.py` (`SavedDart`, `load_turn`)
* `tests/test_accuracy.py`, `test_storage.py`, `test_real.py`, neu `tests/fixtures/real-*`
* `data/turns/20270101-*/meta.json`
* Nur lesen: `prototype/two_darts.py` (Soll-Liste `T`)
* `docs/genauigkeit.md` (Zählweise), `CLAUDE.md` (Fixtures)
* Feature-Dateien: keine

## Work

* [ ] `expected` je Ereignis in `meta.json`: Liste von Feldern, auch leer. Fehlt sie, gilt `confirmed`
* [ ] `evaluate` zählt je Soll-Feld einen Wurf, zusätzliche Treffer getrennt als erfunden. Von Hand ergänzte Darts zählen nicht doppelt
* [ ] `evaluate` trennt Würfe mit 2 und 3 auswertbaren Kameras
* [ ] Solls der 45 Aufnahmen eintragen. Strittige legt der Nutzer fest: `180129-026`, `180304-029`, `182944-037` (manual testing required)
* [ ] Etwa 8 Testfälle, darunter 3 Doppelwürfe. Noch nicht lösbare als `xfail(strict=True)` mit Ursache

## Verification

* [ ] Beispiele für Doppelwurf, leeres Soll und erfundenen Dart werden richtig gezählt
* [ ] `evaluate` an den alten Würfen unverändert: 190/191, 69/70, 86/86
* [ ] `evaluate` an den neuen stimmt mit `prototype/two_darts.py` überein, Abweichungen durch geänderte Solls als Notiz
* [ ] `test_accuracy.py`, `test_storage.py`, `test_real.py` und Ruff ohne Fehler
