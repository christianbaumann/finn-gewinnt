---
id: 05
status: open
dependencies:
- 03
- 04
---

# Task 05: Gelernte Maße im Spiel nutzen

**Ergebnis:** Mit jeder bestätigten Aufnahme passen sich die Maße des Werfers an, der nächste Dart wird damit gemessen. `evaluate` rechnet mit denselben Maßen wie live.

## References

* `design.md#gelernte-maße-je-spieler-speichern`
* `design.md#schnittstellen`
* Voraussetzung: [Erkennung in eigenem Thread](../../2027-01-02-recognition-thread/tasks/01-recognize-in-own-thread.md) ist im Branch
* `src/finn_gewinnt/web/session.py` (`confirm`, `step`), `src/finn_gewinnt/vision/scene.py` (`Shot`, `recognize`, `Scene`)
* `src/finn_gewinnt/storage.py` (`save_turn`, `SavedDart`), `src/finn_gewinnt/accuracy.py` (`_throw`)
* `tests/test_session.py`, `test_storage.py`, `test_accuracy.py`, `test_scene.py`
* `docs/bedienung.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `data/darts.json`: je Spieler ein Satz, ohne Spiel ein gemeinsamer. Fehlt oder ist er unlesbar, gilt `GENERIC_SHAPE`
* [ ] Nach "Aufnahme bestätigen" lernen, ohne Bilder und Anzeige aufzuhalten
* [ ] Gemessen wird mit den Maßen des Werfers zum Zeitpunkt des Wurfs, auch wenn der Auftrag wartet. `Shot.shape` hält sie fest
* [ ] `meta.json` speichert die Maße je Dart, alte Aufnahmen rechnen mit `GENERIC_SHAPE`
* [ ] Simulation lernt nicht
* [ ] Bedienung: Bestätigen verbessert die Erkennung des eigenen Darts

## Verification

* [ ] Zwei Spieler mit verschiedenen Maßen: jeder Dart wird mit denen seines Werfers gemessen
* [ ] Nach Neustart gelten die gelernten Maße weiter
* [ ] Unbekannter Spieler ohne Maße: Messung mit `GENERIC_SHAPE` ab dem ersten Wurf
* [ ] Gespeicherte Aufnahme ergibt mit `evaluate` dasselbe Feld, denselben Status und Hinweis wie live
* [ ] Während des Lernens laufen Erkennung und Anzeige weiter
* [ ] Echte Würfe weiter mindestens 190/191, 69/70, 86/86
* [ ] Genannte Testdateien und Ruff ohne Fehler
