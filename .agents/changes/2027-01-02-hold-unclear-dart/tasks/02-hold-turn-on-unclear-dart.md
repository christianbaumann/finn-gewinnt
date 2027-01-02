---
id: 02
dependencies: []
---

# Task 02: Spielerwechsel bei unklarem Dart sperren

**Ergebnis:** Solange ein zählender Dart "unklar" ist, bleibt die Aufnahme beim Spieler, auch nach dem Ziehen. Ein roter Balken sagt, was zu tun ist. Die Korrektur oder das Löschen des letzten unklaren Darts wertet eine schon gezogene Aufnahme.

## References

* `design.md#ablauf`, `design.md#meldungen`, `design.md#schnittstelle-der-sperre`, `design.md#key-decisions`
* `src/finn_gewinnt/web/session.py` (`step`, `next_turn`, `add`, `correct`, `remove`, `snapshot`), `web/live_app.py`
* `web/static/live.js`, `live.html`
* neu `tests/test_hold_session.py`, `tests/test_hold_browser.py`
* `docs/bedienung.md` ("Spielen"), `CLAUDE.md` (Aufbau)
* Vorher: `2027-01-02-cricket-clock` ist gemergt; `2027-01-02-camera-reconnect` ändert dieselben Dateien
* Feature-Dateien: keine

## Work

* [ ] Sperre und Merker "gezogen" in `LiveSession`, mit und ohne laufendes Spiel; nur zählende Darts sperren (nicht nach Überworfen oder Finish), "knapp" nie
* [ ] Bei `DartsPulled` die gesperrte Aufnahme offen halten und danach erkannte Darts ignorieren
* [ ] Nach `correct` oder `remove` des letzten sperrenden Darts eine gezogene Aufnahme werten
* [ ] `add` ruft nach dem Ziehen nicht `Scene.occupy()` auf
* [ ] `POST /api/next` antwortet während der Sperre mit 409; Spielende und neues Spiel verwerfen die Sperre
* [ ] `/api/state` meldet `unclear` und `pulled`
* [ ] Balken mit den Texten aus dem Design, "Nächste Aufnahme" gesperrt

## Verification

* [ ] Unklarer Dart und Ziehen: Spieler und Aufnahme bleiben, Balken mit "Noch nicht werfen."
* [ ] Korrektur, Abpraller oder Löschen danach wertet und wechselt; bei zwei unklaren erst nach dem zweiten
* [ ] Korrektur vor dem Ziehen: erst das Ziehen wechselt, wie bisher
* [ ] Ein Wurf nach dem Ziehen während der Sperre erscheint nicht in der Aufnahme
* [ ] Nach von Hand ergänztem Dart im gezogenen Zustand erzeugt die leere Scheibe kein weiteres `DartsPulled`
* [ ] "Nächste Aufnahme" ist gesperrt, "Beenden" geht
* [ ] Unklarer Dart nach Überworfen oder Finish sperrt nicht
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
