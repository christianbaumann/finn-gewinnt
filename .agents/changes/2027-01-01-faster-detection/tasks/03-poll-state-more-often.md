---
id: 03
status: done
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

* [x] `POLL_MS` von 100 auf 30
* [x] Prüfen, ob `receive` bei unverändertem Stand unnötig neu zeichnet, nur dann anpassen
* [x] Prüfen, ob Browsertests vom alten Takt abhängen

## Verification

* [x] Im Browser kommen mindestens 20 Abfragen je Sekunde an, vorher höchstens 10
  * **Note:** `test_live_page_asks_for_the_state_at_least_20_times_a_second` in der Simulation. Mit laufender Erkennung (Mac, HTTP-Client im selben Takt): ohne Task 01 16 bis 20 je Sekunde, mit Task 01 etwa 26, mit 100 ms höchstens 9
* [x] Auswahl eines Treffers, Ansagen und Meldung bei Verbindungsverlust funktionieren wie vorher
  * **Note:** vorhandene Browsertests unter Windows, dazu Durchsicht von `live.js`, `game.js`, `result.js`, `calls.js`: neu gezeichnet wird nur bei Änderung
* [x] `tests/test_browser.py` am Mac und unter Windows (`gh workflow run windows.yml`) grün
  * **Note:** [Windows-Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53131710314), 24 bestanden. Am Mac nicht ausgeführt: UI-Tests laufen nach Vorgabe des Nutzers nur in GitHub Actions
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** `test_web.py`, `test_session.py` und Ruff am Mac
