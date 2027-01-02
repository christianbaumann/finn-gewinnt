---
id: 03
dependencies:
- 01
---

# Task 03: Zeiten je Dart speichern

**Ergebnis:** Jede Aufnahme zeigt je Dart, wo die Zeit blieb: Ruhe, Bildabstand, Warten oder Rechnen.

## References

* `design.md#gespeicherte-werte`
* `src/finn_gewinnt/vision/scene.py` (`Shot`), `src/finn_gewinnt/web/recognition.py`, `src/finn_gewinnt/web/session.py` (`_Capture`, `_save`)
* `src/finn_gewinnt/storage.py` (`save_turn`)
* `tests/test_scene.py`, `test_recognition.py`, `test_session.py`, `test_storage.py`
* `docs/genauigkeit.md` (Messen)
* Feature-Dateien: keine

## Work

* [ ] `quiet` und `frame_gap` aus den Zeitstempeln der Bilder in `Scene`, `waited` und `computed` aus der Warteschlange
* [ ] `timing` je Dart mit Bildern in `meta.json`
* [ ] Bedeutung der vier Werte in `genauigkeit.md`

## Verification

* [ ] Bildfolge mit einer Lücke von 1 s: `frame_gap` etwa 1
* [ ] Künstlich verlängertes `recognize`: `computed` beim ersten, `waited` beim zweiten Dart entsprechend hoch
* [ ] Darts von Hand ohne Bild haben kein `timing`, alte Aufnahmen laden wie bisher
* [ ] Genannte Testdateien und Ruff ohne Fehler
