---
id: 05
status: todo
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

* [ ] `POST /api/game/undo` über `Game.undo`, die zurückgeholte Aufnahme bekommt eine neue Nummer
* [ ] Ablehnen, solange die laufende Aufnahme Darts enthält oder es keine vorige gibt
* [ ] Bestätigen bei zurückgeholten Aufnahmen sperren. War die Aufnahme bestätigt, setzt eine Änderung ihr `verified` auf `false`
* [ ] Knopf im Spielstand
* [ ] `docs/bedienung.md`: falsche Aufnahme nachträglich korrigieren

## Verification

* [ ] Zurückgeholte Darts lassen sich ändern, löschen und ergänzen, danach stimmt der Rest
* [ ] Fiel der erste Dart heraus: Rückgängig, zwei weitere Darts werfen, alle drei zählen für denselben Spieler
* [ ] Ein falsches Finish lässt sich nach Beginn des nächsten Legs zurücknehmen, der Anwurf stimmt danach
* [ ] Mehrfaches Rückgängig führt bis zum Spielbeginn
* [ ] Verspätete Klicks auf die alte Aufnahmenummer werden abgewiesen
* [ ] `evaluate` zählt eine nachträglich geänderte, bestätigte Aufnahme nicht mehr mit
* [ ] Alle Tests und der Linter laufen fehlerfrei
