---
id: 07
dependencies:
- 03
- 05
- 06
---

# Task 07: Verlauf für Cricket und Around the Clock

**Ergebnis:** Der Verlauf zeigt für Cricket den MPR je Wertung und für Around the Clock Trefferquote je Feld und Ziel sowie beste und mittlere Darts je Modus.

## References

* `design.md#verlauf-je-spieler`
* `domain/history.py`, `web/static/history.js`
* `tests/test_history.py`, `tests/test_history_browser.py`
* `docs/bedienung.md`, `README.md`
* Feature-Dateien: keine

## Work

* [ ] Werte für Cricket: MPR gesamt und je Wertung
* [ ] Werte für Around the Clock: Trefferquote je Feld und Ziel, beste und mittlere Darts je Modus
* [ ] `README.md` um Cricket, Around the Clock und Verlauf ergänzen

## Verification

* [ ] MPR über mehrere Spiele ist Marks / Aufnahmen, nicht der Mittelwert der Spiele
* [ ] Felder (Single, Double, Triple, inneres, äußeres) werden nicht vermischt
* [ ] Ein Spieler ohne Spiele einer Art sieht dafür keine Werte und keinen Fehler
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
