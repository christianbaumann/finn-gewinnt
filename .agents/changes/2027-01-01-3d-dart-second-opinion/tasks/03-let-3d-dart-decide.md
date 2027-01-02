---
id: 03
status: open
dependencies:
- 01
- 02
---

# Task 03: 3D-Dart entscheidet bei knappen Regeln

**Ergebnis:** Sind sich die Regeln nicht sicher oder finden sie nichts, liefert der 3D-Dart das Feld. Jeder Widerspruch trägt den Prüfhinweis.

## References

* `design.md#ablauf`
* `design.md#3d-dart-gewinnt-wenn-die-regeln-knapp-sind`
* `design.md#bei-jedem-dart-rechnen`
* `src/finn_gewinnt/vision/scene.py` (nur `recognize`), `tests/test_scene.py`, `tests/test_real.py`
* `tools/measure_time.py`, `tests/test_measure_time.py`, `windows/helfer.py`: zählen den 3D-Dart sonst doppelt
* Nur lesen: `vision/dart_fit.py`, `cli.py` (`detect`) und `tools/record.py` (rufen `recognize` ohne leere Scheibe), `prototype/two_darts.py`
* `docs/genauigkeit.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `recognize` ruft nach den Regeln `fit_dart` mit `GENERIC_SHAPE` auf, Umfang nach der Entscheidung aus Task 01
* [ ] Vergleich nach `design.md#ablauf`, je Zweig ein Test
* [ ] Hat sich nur ein steckender Dart bewegt, bleibt es bei keinem Treffer
* [ ] Zeitmessung und Helfer an den neuen Umfang von `recognize` anpassen
* [ ] Ergebnis als Abschnitt in `genauigkeit.md`, Ablauf und Grenzen in `CLAUDE.md`

## Verification

* [ ] 84 neue einzelne Darts mit dem Soll aus `prototype/two_darts.py`: mindestens 78 richtig
* [ ] Alte Würfe: mindestens 190/191, 69/70, 86/86
* [ ] Kein falscher Treffer mit "sicher"
* [ ] Hinweise und Fehler ohne Hinweis als Notiz
* [ ] Langsamster Dart samt Ruhe unter 1 s am Mac, Windows-Messung des Nutzers als Notiz
* [ ] Ohne neuen Dart (Hand, gezogene Darts, Bewegung daneben) entsteht kein zusätzlicher Treffer
* [ ] `test_scene.py`, `test_real.py`, `test_synthetic.py`, `test_recorded.py`, `test_session.py`, `test_measure_time.py` und Ruff ohne Fehler
* [ ] Erst nach `main`, wenn dort die [Erkennung in eigenem Thread](../../2027-01-02-recognition-thread/tasks/01-recognize-in-own-thread.md) liegt
