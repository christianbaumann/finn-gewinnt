---
id: 03
status: done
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

* [x] `LiveSession` mit `source=None`: keine Auswertung, kein Thread; Zustand meldet `"simulated": true`
* [x] "Bestätigen" lehnt der Server ab
* [x] Seite blendet Kamerabilder, Warnungen, Erkennungsstatus und "Aufnahme bestätigen" aus, zeigt "Simulation"

## Verification

* [x] Im Browser ohne Kameras ein 501-Leg bis zum Ergebnis spielen, "Nächste Aufnahme" wertet
  **Note:** `test_simulation_plays_a_leg_by_clicking_the_board`, Windows-Lauf 52936593683
* [x] Korrektur, Löschen, Abpraller, Rückgängig und Ansagen wirken wie mit Kameras
  **Note:** Vergleichstest in `tests/test_session.py`; hörbare Ansagen prüft kein Test
* [x] `POST /api/confirm` antwortet in der Simulation mit 409
  **Note:** `tests/test_session.py`
* [x] Mit Kameras sieht und verhält sich die Seite wie bisher
  **Note:** bestehende Browsertests, Lauf 52936593683
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
  **Note:** Lauf 52936593683 (131 passed), Ruff lokal
