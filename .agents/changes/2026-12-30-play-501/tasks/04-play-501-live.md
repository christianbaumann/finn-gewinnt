---
id: 04
status: todo
dependencies:
- 01
- 02
---

# Task 04: 501 live spielen

**Ergebnis:** 1 bis 4 Spieler spielen 501 an der Scheibe: Das Ziehen der Darts wertet die Aufnahme und gibt an den Nächsten ab, der Spielstand steht groß über der Live-Seite.

## References

* `design.md#ablauf`
* `design.md#oberfläche`
* `design.md#schnittstelle`
* `design.md#aufbau`
* `design.md#ziehen-der-darts-wertet-die-aufnahme`
* `src/finn_gewinnt/web/session.py`: `_finish_turn`, `next_turn`, `snapshot`
* `src/finn_gewinnt/web/live_app.py`
* `src/finn_gewinnt/web/static/live.html`, `live.js`, neu: `game.js`
* `tests/test_session.py`, `tests/test_browser.py`
* Feature-Dateien: keine

## Work

* [ ] `LiveSession` hält ein `Game` oder keins und übergibt ihm beendete Aufnahmen. Gezogen ohne erkannten Dart: Spieler bleibt dran. "Nächste Aufnahme" ohne Dart: zählt 0
* [ ] `POST /api/game` und `DELETE /api/game`, `game` im Zustand mit Vorschau der laufenden Aufnahme und Checkout-Vorschlag
* [ ] Spielstart: Namen eingeben, sortieren, entfernen, Gewinn-Legs, "bis alle fertig sind". Speichern der Namen folgt in Task 06
* [ ] Spielstand laut Skizze in `game.js`. Allein entfällt der Rückstand
* [ ] `live.js` löst je Antwort das Ereignis `state` aus
* [ ] Am Spielende nur den Sieger nennen und keine weiteren Aufnahmen werten. Das Ergebnis folgt in Task 07
* [ ] `docs/bedienung.md`: Spiel starten und spielen

## Verification

* [ ] Mit gespeicherten Bildern: Darts ziehen senkt den Rest des Spielers und gibt an den nächsten ab
* [ ] Eine Korrektur vor dem Ziehen ändert Rest, Überworfen und Finish sofort
* [ ] "Nächste Aufnahme" ohne Dart gibt mit 0 Punkten ab, Ziehen ohne erkannten Dart nicht
* [ ] Der Checkout-Vorschlag ändert sich mit jedem Dart
* [ ] Ungültige Einstellungen ergeben eine verständliche Meldung
* [ ] Browsertest: Spiel zu zweit starten, werfen, Spielstand sehen
* [ ] Ohne Spiel bleibt alles wie heute, die vorhandenen Tests laufen unverändert
* [ ] Alle Tests und der Linter laufen fehlerfrei
