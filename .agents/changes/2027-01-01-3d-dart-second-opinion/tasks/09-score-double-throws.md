---
id: 09
status: open
dependencies:
- 03
- 08
---

# Task 09: Doppelwurf als zwei Treffer werten

**Ergebnis:** Landen zwei Darts in einem Ereignis, erscheinen beide in der Aufnahme, der weitere mit "bitte prüfen".

## References

* `design.md#mehrere-darts-je-ereignis`, `design.md#schnittstellen`
* Voraussetzung: [Erkennung in eigenem Thread](../../2027-01-02-recognition-thread/tasks/01-recognize-in-own-thread.md) ist im Branch
* `src/finn_gewinnt/vision/scene.py` (`Recognition`, `recognize`, `NewDart`)
* `src/finn_gewinnt/web/recognition.py`, `src/finn_gewinnt/web/session.py` (Übernahme der Treffer, `_Capture`)
* `src/finn_gewinnt/accuracy.py`, `storage.py` (`save_turn`), `cli.py` (`detect`), `tools/record.py`, `tools/synth/`: alle lesen `hit`
* `tests/test_scene.py`, `test_session.py`, `test_accuracy.py`, `test_storage.py`, `test_real.py`
* `docs/bedienung.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `Recognition.hits` statt `hit`, alle Aufrufer angepasst
* [ ] Höchstens so viele Treffer, wie in der Aufnahme noch fehlen
* [ ] Beide Darts teilen sich die Bilder, `meta.json` bleibt für `evaluate` eindeutig
* [ ] Korrigieren und Löschen eines der beiden lässt den anderen unberührt
* [ ] Bedienung: Reihenfolge bei Doppelwürfen prüfen, wichtig beim Auschecken

## Verification

* [ ] Testfälle mit Doppelwurf aus Task 07, soweit dort vorhanden, sind ohne `xfail` grün. Sonst Ursache als Notiz
* [ ] Doppelwurf als Dart 3 und 4: nur ein Treffer
* [ ] Gespeicherter Doppelwurf ergibt mit `evaluate` dieselben Felder wie live
* [ ] Alte Würfe weiter mindestens 190/191, 69/70, 86/86
* [ ] Genannte Testdateien und Ruff ohne Fehler
