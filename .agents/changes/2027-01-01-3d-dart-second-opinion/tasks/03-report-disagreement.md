---
id: 03
status: open
dependencies:
- 01
- 02
---

# Task 03: Widerspruch beider Messungen melden

**Ergebnis:** Jeder Dart wird mit den Regeln und dem 3D-Dart gemessen. Widersprechen sich die Felder, gilt das der Regeln, höchstens "knapp" und mit Prüfhinweis.

## References

* `design.md#ablauf`
* `design.md#regeln-gewinnen-bei-widerspruch`
* `design.md#bei-jedem-dart-rechnen`
* `src/finn_gewinnt/vision/scene.py` (`recognize`), `tests/test_scene.py`, `tests/test_real.py`
* Nur lesen: `vision/dart_fit.py`, `cli.py` (`detect`) und `tools/record.py` (rufen `recognize` ohne leere Scheibe)
* `docs/genauigkeit.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `recognize` ruft nach den Regeln `fit_dart` mit `GENERIC_SHAPE` auf, Umfang nach der Entscheidung aus Task 01
* [ ] Vergleich nach `design.md#ablauf`, auch wenn nur der 3D-Dart etwas findet oder er sich enthält
* [ ] Hat sich nur ein steckender Dart bewegt, bleibt es bei keinem Treffer
* [ ] Tests je Zweig des Vergleichs: einig, uneinig, Enthaltung, nur 3D-Dart, nur bewegter Dart
* [ ] Ergebnis als Abschnitt in `genauigkeit.md`, Ablauf und Grenzen in `CLAUDE.md`

## Verification

* [ ] Feld der Regeln an allen echten Würfen unverändert: mindestens 190/191, 69/70, 86/86
* [ ] Kein falscher Treffer mit "sicher"
* [ ] Hinweise und Fehler ohne Hinweis an echten Würfen mit `evaluate` gemessen, als Notiz
* [ ] Langsamster Dart samt Ruhe unter 1 s am Mac, Windows-Messung des Nutzers als Notiz
* [ ] Ohne neuen Dart (Hand, gezogene Darts, Bewegung daneben) entsteht kein zusätzlicher Treffer
* [ ] `test_scene.py`, `test_real.py`, `test_synthetic.py`, `test_recorded.py`, `test_session.py` und Ruff ohne Fehler
