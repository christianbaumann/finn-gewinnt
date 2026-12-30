---
id: 04
status: done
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

* [x] `LiveSession` hält ein `Game` oder keins und übergibt ihm beendete Aufnahmen. Gezogen ohne erkannten Dart: Spieler bleibt dran. "Nächste Aufnahme" ohne Dart: zählt 0
* [x] `POST /api/game` und `DELETE /api/game`, `game` im Zustand mit Vorschau der laufenden Aufnahme und Checkout-Vorschlag
* [x] Spielstart: Namen eingeben, sortieren, entfernen, Gewinn-Legs, "bis alle fertig sind". Speichern der Namen folgt in Task 06
* [x] Spielstand laut Skizze in `game.js`. Allein entfällt der Rückstand
* [x] `live.js` löst je Antwort das Ereignis `state` aus
* [x] Am Spielende nur den Sieger nennen und keine weiteren Aufnahmen werten. Das Ergebnis folgt in Task 07
* [x] `docs/bedienung.md`: Spiel starten und spielen

## Verification

* [x] Mit gespeicherten Bildern: Darts ziehen senkt den Rest des Spielers und gibt an den nächsten ab
* [x] Eine Korrektur vor dem Ziehen ändert Rest, Überworfen und Finish sofort
* [x] "Nächste Aufnahme" ohne Dart gibt mit 0 Punkten ab, Ziehen ohne erkannten Dart nicht
* [x] Der Checkout-Vorschlag ändert sich mit jedem Dart
* [x] Ungültige Einstellungen ergeben eine verständliche Meldung
* [x] Browsertest: Spiel zu zweit starten, werfen, Spielstand sehen
* [x] Ohne Spiel bleibt alles wie heute, die vorhandenen Tests laufen unverändert
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_session.py`, `tests/test_game.py`, `tests/test_browser.py`, Zweitprüfung. Commit `20aeb28`. Im Browser nicht eigens getestet: "nach unten", Legs-Eingabe, Checkbox. Lesbarkeit und echte Scheibe in Task 09.

**Abweichungen/Ergänzungen:** Spielstart verwirft die offene Aufnahme. Angezeigter Average ist der des Spiels. Sieger erscheint schon in der Vorschau. `Standing.lead` ergänzt. "Beenden" fragt nicht nach. Neukalibrierung mitten in der Aufnahme wertet sie.

**Nebenbefund:** `serve()` in `tests/test_browser.py` kann nach einem roten Browsertest beim Beenden hängen.
