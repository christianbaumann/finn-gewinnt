---
id: 03
status: done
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

* [x] `black` in `LiveSession.snapshot` aus `Scene.black`
* [x] Bei jedem Wechsel Warnung mit Kameraname und unique ID loggen
* [x] Ansagen aus Task 02 über `CallLog`: Ausfall und Rückkehr auch ohne Spiel, Ausfall erneut bei `start_game` (nach "Game On")
* [x] Roter Balken im Stil von `#connection`, Text aus dem Design, ohne Kalibrier-Link
* [x] Abschnitt zur verrutschten Kamera in `docs/bedienung.md` um die schwarze ergänzen

## Verification

* [x] Schwarze Kamera: roter Balken nennt sie, kein "verrutscht"; er verschwindet, sobald sie wieder ein Bild liefert
* [x] Je Ausfall und Rückkehr genau eine Ansage, mit und ohne Spiel
* [x] Spielstart bei schwarzer Kamera sagt den Ausfall erneut an
* [x] Log enthält beide Wechsel mit unique ID
* [x] `test_session.py`, `test_calls.py`, `test_browser.py` (Balken und Meldung zur verrutschten Kamera) und Ruff ohne Fehler

## Notizen

* Kamera-Ansagen überstehen Spielbeginn und -ende, sonst gingen noch nicht gespielte verloren
* `test_live_page_shows_darts_and_lost_connection` war auf Actions einmal rot (Klick auf den Punkt), im Wiederholungslauf hier und auf `main` grün: unzuverlässig
* Offen von Hand: MP3 anhören, echter Kameraausfall am Windows-Rechner
