---
id: 05
status: done
dependencies:
- 04
---

# Task 05: Aufnahmen rückgängig machen

**Ergebnis:** "Rückgängig" gibt dem vorigen Spieler seine Aufnahme samt Darts zurück, auch über Leg-Grenzen und nach dem Spielende.

## References

* `design.md#korrigieren-und-rückgängig`
* `design.md#rückgängig-statt-freier-änderung-alter-aufnahmen`
* `src/finn_gewinnt/web/session.py`, `web/live_app.py`, `web/static/game.js`
* `src/finn_gewinnt/storage.py`: `verified` in `meta.json` ändern, ohne die Bilder neu zu schreiben
* `tests/test_session.py`, `tests/test_storage.py`
* Feature-Dateien: keine

## Work

* [x] `POST /api/game/undo` über `Game.undo`, die zurückgeholte Aufnahme bekommt eine neue Nummer
* [x] Ablehnen, solange die laufende Aufnahme Darts enthält oder es keine vorige gibt
* [x] Bestätigen bei zurückgeholten Aufnahmen sperren. War die Aufnahme bestätigt, setzt eine Änderung ihr `verified` auf `false`
* [x] Knopf im Spielstand
* [x] `docs/bedienung.md`: falsche Aufnahme nachträglich korrigieren

## Verification

* [x] Zurückgeholte Darts lassen sich ändern, löschen und ergänzen, danach stimmt der Rest
* [x] Fiel der erste Dart heraus: Rückgängig, zwei weitere Darts werfen, alle drei zählen für denselben Spieler
* [x] Ein falsches Finish lässt sich nach Beginn des nächsten Legs zurücknehmen, der Anwurf stimmt danach
* [x] Mehrfaches Rückgängig führt bis zum Spielbeginn
* [x] Verspätete Klicks auf die alte Aufnahmenummer werden abgewiesen
* [x] `evaluate` zählt eine nachträglich geänderte, bestätigte Aufnahme nicht mehr mit
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_session.py`, `tests/test_storage.py`, `tests/test_game_storage.py`, `tests/test_browser.py`, Zweitprüfung. Commits `1eebe4c 4794eb7`. An der echten Scheibe nicht geprüft (Task 09).

**Abweichung:** Gesperrt ist "Rückgängig" nur bei neuen Darts oder geänderter zurückgeholter Aufnahme, sonst wäre es nicht wiederholbar.

**Offene Randfälle:** Klick während der Erkennung legt den Dart zur vorigen Aufnahme. Rückgängig nach Spielende plus "Beenden" speichert ohne die Finish-Aufnahme. Scheitert das Entwerten (500) und wird ohne weitere Änderung gewertet, bleibt `verified: true`.
