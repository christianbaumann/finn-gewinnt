---
id: 03
dependencies: []
---

# Task 03: Spielen ohne Kameras

**Ergebnis:** Sitzung und Spielseite laufen ohne Bildquelle: Klicks auf die Scheibe zählen als Darts, 501 ist damit vollständig spielbar.

## References

* `design.md#simulation-ist-dieselbe-sitzung-ohne-kameras`
* `design.md#aufnahmeende-in-der-simulation`
* `design.md#oberfläche`
* `src/finn_gewinnt/web/session.py`: `LiveSession`
* `web/live_app.py`
* `web/static/live.html`, `live.js`
* `tests/test_session.py`, `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [ ] `LiveSession` mit `source=None`: keine Auswertung, kein Thread; Zustand meldet `"simulated": true`
* [ ] "Bestätigen" lehnt der Server ab
* [ ] Seite blendet Kamerabilder, Warnungen, Erkennungsstatus und "Aufnahme bestätigen" aus, zeigt "Simulation"

## Verification

* [ ] Im Browser ohne Kameras ein 501-Leg bis zum Ergebnis spielen, "Nächste Aufnahme" wertet
* [ ] Korrektur, Löschen, Abpraller, Rückgängig und Ansagen wirken wie mit Kameras
* [ ] `POST /api/confirm` antwortet in der Simulation mit 409
* [ ] Mit Kameras sieht und verhält sich die Seite wie bisher
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
