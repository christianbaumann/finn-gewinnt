---
id: 03
status: open
dependencies: []
---

# Task 03: Stand häufiger abfragen

**Ergebnis:** Ein Treffer erscheint im Mittel etwa 35 ms früher im Browser, die Ansage beginnt entsprechend früher.

## References

* PR 1, Feature-Branch `2027-01-01-faster-detection`
* `design.md#häufiger-abfragen`
* `src/finn_gewinnt/web/static/live.js` (`POLL_MS`, `poll`)
* `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [ ] `POLL_MS` von 100 auf 30
* [ ] Prüfen, ob `receive` bei unverändertem Stand unnötig neu zeichnet, nur dann anpassen
* [ ] Prüfen, ob Browsertests vom alten Takt abhängen

## Verification

* [ ] Im Browser kommen mindestens 20 Abfragen je Sekunde an, vorher höchstens 10
* [ ] Auswahl eines Treffers, Ansagen und Meldung bei Verbindungsverlust funktionieren wie vorher
* [ ] `tests/test_browser.py` am Mac und unter Windows (`gh workflow run windows.yml`) grün
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
