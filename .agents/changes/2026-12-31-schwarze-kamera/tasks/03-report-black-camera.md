---
id: 03
dependencies:
- 01
- 02
---

# Task 03: Ausfall in `live` melden

**Ergebnis:** `live` zeigt eine schwarze Kamera mit rotem Balken an, sagt Ausfall und Rückkehr an und schreibt beides ins Log.

## References

* `design.md#roter-balken-ohne-kalibrier-link`
* `design.md#wann-angesagt-wird`
* `design.md#loggen-statt-ursache-jagen`
* Geändert: `src/finn_gewinnt/web/session.py`, `web/calls.py`, `web/static/live.js`, `web/static/live.html`, `tests/test_session.py`, `tests/test_calls.py`, `tests/test_browser.py`, `docs/bedienung.md`
* Feature-Files: keine

## Work

* [ ] `black` in `LiveSession.snapshot` aus `Scene.black`
* [ ] Bei jedem Wechsel Warnung mit Kameraname und unique ID loggen
* [ ] Ansagen aus Task 02 über `CallLog`: Ausfall und Rückkehr auch ohne Spiel, Ausfall erneut bei `start_game` (nach "Game On")
* [ ] Roter Balken im Stil von `#connection`, Text aus dem Design, ohne Kalibrier-Link
* [ ] Abschnitt zur verrutschten Kamera in `docs/bedienung.md` um die schwarze ergänzen

## Verification

* [ ] Schwarze Kamera: roter Balken nennt sie, kein "verrutscht"; er verschwindet, sobald sie wieder ein Bild liefert
* [ ] Je Ausfall und Rückkehr genau eine Ansage, mit und ohne Spiel
* [ ] Spielstart bei schwarzer Kamera sagt den Ausfall erneut an
* [ ] Log enthält beide Wechsel mit unique ID
* [ ] `test_session.py`, `test_calls.py`, `test_browser.py` (Balken und Meldung zur verrutschten Kamera) und Ruff ohne Fehler
