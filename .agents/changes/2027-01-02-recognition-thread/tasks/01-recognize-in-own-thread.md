---
id: 01
dependencies: []
---

# Task 01: Erkennung in eigenen Thread verlegen

**Ergebnis:** Darts, die während einer Berechnung treffen, werden einzeln und in der Reihenfolge des Wurfs erkannt.

## References

* `design.md#ablauf`, `design.md#berührte-stellen`, `design.md#abnahme`
* `src/finn_gewinnt/vision/scene.py` (`Scene.update`, `_evaluate`, `_start_empty`, `_new_dart`, Ereignisse), nicht `recognize`
* Neu: `src/finn_gewinnt/web/recognition.py` (Warteschlange und Thread), `tests/test_recognition.py`
* `src/finn_gewinnt/web/session.py` (`step`, `next_turn`, `start_game`, `recalibrate`, `undo`, `snapshot`, `start`, `stop`)
* `tests/test_scene.py`, `test_session.py`, `test_cameras_check.py`, `test_synth_generate.py`, `test_live_start.py`, `test_browser.py`
* `CLAUDE.md` (Aufbau)
* Feature-Dateien: keine

## Work

* [ ] `Scene` meldet den `Shot` und die wieder leere Scheibe, ohne `recognize` aufzurufen
* [ ] `web/recognition.py`: eine Warteschlange, ein Thread, `recognize` ohne `LiveSession._lock`. "Gezogen" läuft durch dieselbe Warteschlange
* [ ] `LiveSession` übernimmt die Ergebnisse. Ein Fehler in der Berechnung hält weder Thread noch Kameras an, der Nutzer sieht die Meldung wie heute
* [ ] Aktionen bei wartenden Aufträgen nach der Tabelle in `design.md#ablauf`. "Nächste Aufnahme" wartet ohne gehaltenes Lock
* [ ] `phase` meldet "rechnet", solange Aufträge warten. `live.js` zeigt die Phase bereits an
* [ ] Falle: Ein spätes Ergebnis darf die inzwischen leere Scheibe nicht als belegt markieren
* [ ] Falle: Ein Ergebnis von vor einem neuen Spiel oder einer Neukalibrierung wird verworfen

## Verification

* [ ] `recognize` künstlich auf 3 s verlängert, 3 Darts in dieser Zeit: 3 Treffer in richtiger Reihenfolge
* [ ] Dieselbe Folge, danach gezogen: Die Aufnahme endet erst nach dem dritten Ergebnis
* [ ] Änderung ohne Dartachse, danach wieder leer: Die Aufnahme endet nicht, wie heute
* [ ] Je Aktion aus der Tabelle ein Test mit wartendem Auftrag
* [ ] Während der Berechnung antwortet `/api/state` sofort
* [ ] `stop()` beendet beide Threads
* [ ] Genannte Testdateien und Ruff ohne Fehler, `test_browser.py` im Windows-Lauf
