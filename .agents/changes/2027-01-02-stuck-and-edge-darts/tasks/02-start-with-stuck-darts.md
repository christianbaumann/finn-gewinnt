---
id: 02
dependencies: []
---

# Task 02: Start mit steckenden Darts

**Ergebnis:** Startet die App mit steckenden Darts, zählt ihr Ziehen nicht als Wurf.

## References

* `design.md#lösung` (samt "Offen"), `design.md#abnahme`
* `src/finn_gewinnt/vision/scene.py` (`Scene.__init__`, `update`, Leerbilder)
* `tests/test_scene.py`, `tests/test_live_start.py`
* Nur beim Ersatzplan: `src/finn_gewinnt/web/session.py` (`snapshot`), `web/static/live.js`, `live.html`, `docs/bedienung.md`, `tests/test_browser.py`
* Nur lesen: `prototype/pull.py`, `vision/calibration.py` (`align`)
* Feature-Dateien: keine

## Work

* [ ] `pull.py`, Fall "Start mit Darts", als fehlschlagender Test
* [ ] Messen, ob die Kalibrierbilder nach `relit` der leeren Scheibe gleichen: am Mac, wo `data/calibration` zu Aufnahmen passt, sonst am Windows-Rechner (manual testing required)
* [ ] Taugen sie: als weiteres Leerbild nutzen, bis eine leere Scheibe gesehen wurde
* [ ] Taugen sie nicht: Ersatzplan, Hinweis "Bitte Darts ziehen" und Wertung erst ab leerer Scheibe

## Verification

* [ ] Messwerte und gewählter Weg als Notiz
* [ ] Start mit steckenden Darts, dann Ziehen: kein Treffer, danach zählt der erste Wurf richtig
* [ ] Start mit leerer Scheibe unverändert
* [ ] Verrutschte oder schwarze Kamera beim Start: Verhalten wie heute
* [ ] Genannte Testdateien und Ruff ohne Fehler, beim Ersatzplan `test_browser.py` im Windows-Lauf
