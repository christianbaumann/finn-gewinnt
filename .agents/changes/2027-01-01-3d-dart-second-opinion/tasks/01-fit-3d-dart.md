---
id: 01
status: open
dependencies: []
---

# Task 01: 3D-Dart schnell und für unbekannte Darts anpassen

**Ergebnis:** `fit_dart` findet den Einstich aus allen Kamerabildern zugleich oder enthält sich. Tempo und Treffsicherheit für bekannte und unbekannte Darts sind gemessen, die Entscheidung für Einbau oder Abbruch steht. Die Erkennung nutzt es noch nicht.

## References

* `design.md#prototyp`
* `design.md#schnittstellen`
* `design.md#abbruchgrenzen-nach-schritt-1`
* `design.md#tempo-zuerst-mit-abbruch`
* Neu: `src/finn_gewinnt/vision/dart_fit.py`, `tests/test_dart_fit.py`
* Umzug nach `src/finn_gewinnt/vision/`: `tools/synth/camera.py` (`Camera`, `camera_from`), aus `tools/synth/model.py` `Placement`
* Importe anpassen: `tools/synth/*.py`, `tests/test_synth_*.py`
* Nur lesen: `prototype/exp.py` (`coarse`, `joint`, `views`), `tools/synth/rebuild.py` (`overlap`), `vision/dart_axis.py` (`change_mask`, `relit`)
* Daten: `data/turns*` im Haupt-Checkout, `tests/fixtures/real-*`, `synth-*`
* Feature-Dateien: keine

## Work

* [ ] Kameramodell und Lage umziehen, `tools/synth` nutzt sie von dort. Keine Abhängigkeit von Mitsuba in `src/`
* [ ] `DartShape` mit `GENERIC_SHAPE`: Achse und Schaft zählen viel, Flights wenig
* [ ] `fit_dart` nach `design.md#schnittstellen`: Pixel hinter steckenden Darts sagen nichts aus, bei schlechter Deckung Enthaltung
* [ ] Tempo: Suche an den vorhandenen Achsen beginnen, verkleinerte Masken. Ohne brauchbare Achsen über die ganze Scheibe
* [ ] Unabhängigkeit neu messen: Übereinstimmung mit den Regeln bei Suche ab den Achsen gegen freie Suche
* [ ] Künstlichen Satz `varianten` mit neuem Startwert erzeugen (nicht 1 oder 2) und daran prüfen
* [ ] Messbefehl für den Windows-Rechner bereitstellen, Messung durch den Nutzer
* [ ] Tests: freier Dart, Dart neben steckenden, zu wenig zu sehen ergibt `None`

## Verification

* [ ] Alle Abbruchgrenzen mit Messwert als Notiz, auch wenn sie reißen
* [ ] Anteil der Enthaltungen an echten und künstlichen Würfen als Notiz
* [ ] Echte Würfe unter 1 px verschoben: Anteil "einig, aber falsch" als Notiz, Ziel höchstens 1 %
* [ ] Entscheidung als Notiz: bei jedem Dart, nur bei "knapp" oder Abbruch. Bei Abbruch Rückfrage beim Nutzer, Task 03 bis 06 entfallen
* [ ] Feld und Status der bisherigen Erkennung an allen echten Würfen unverändert
* [ ] `tests/test_dart_fit.py`, `tests/test_synth_*.py` und Ruff ohne Fehler
