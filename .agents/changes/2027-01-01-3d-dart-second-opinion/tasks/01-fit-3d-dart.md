---
id: 01
status: blocked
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

* [x] Kameramodell und Lage umziehen, `tools/synth` nutzt sie von dort. Keine Abhängigkeit von Mitsuba in `src/`
* [x] `DartShape` mit `GENERIC_SHAPE`: Achse und Schaft zählen viel, Flights wenig
* [x] `fit_dart` nach `design.md#schnittstellen`: Pixel hinter steckenden Darts sagen nichts aus, bei schlechter Deckung Enthaltung
* [x] Tempo: Suche an den vorhandenen Achsen beginnen, verkleinerte Masken. Ohne brauchbare Achsen über die ganze Scheibe
* [x] Unabhängigkeit neu messen: Übereinstimmung mit den Regeln bei Suche ab den Achsen gegen freie Suche
* [x] Künstlichen Satz `varianten` mit neuem Startwert erzeugen (nicht 1 oder 2) und daran prüfen
* [ ] Messbefehl für den Windows-Rechner bereitstellen (erledigt: `tools/measure_time.py`), Messung durch den Nutzer (manual testing required)
* [x] Tests: freier Dart, Dart neben steckenden, zu wenig zu sehen ergibt `None`

## Verification

* [ ] Alle Abbruchgrenzen mit Messwert als Notiz, auch wenn sie reißen (manual testing required)
  * **Note:** fehlt nur die Zeit am Windows-Rechner, Mac 0,74 s. 347 echte Würfe: einig, aber falsch 0, uneinig 4. `real-*`: 7 von 7 nicht dasselbe falsche Feld, 6 richtig. Künstlich einig, aber falsch: 0,8 % (Startwert 1) und 0,4 % (Startwert 3). Nur der Teil `schwierig` von Startwert 1 liegt mit 4 von 360 (1,1 %) darüber. Von zwei Agenten getrennt gerechnet
* [x] Anteil der Enthaltungen an echten und künstlichen Würfen als Notiz
  * **Note:** echt 5 von 347 (1,4 %), künstlich 1,9 % und 2,5 %
* [x] Echte Würfe unter 1 px verschoben: Anteil "einig, aber falsch" als Notiz, Ziel höchstens 1 %
  * **Note:** 0 % beim Umsetzen, 0,3 % (1 von 333) beim Nachrechnen mit anderen Zufallswerten
* [ ] Entscheidung als Notiz: bei jedem Dart, nur bei "knapp" oder Abbruch. Bei Abbruch Rückfrage beim Nutzer, Task 03 bis 06 entfallen (manual testing required)
  * **Note:** vorläufig "bei jedem Dart", endgültig nach der Windows-Messung. "Nur bei knapp" hilft nicht, der langsamste Dart ist selbst "knapp"
* [x] Feld und Status der bisherigen Erkennung an allen echten Würfen unverändert
  * **Note:** `evaluate` 190/191, 69/70, 86/86, Erkennungscode unberührt
* [x] `tests/test_dart_fit.py`, `tests/test_synth_*.py` und Ruff ohne Fehler
  * **Note:** 209 Tests am Mac samt Gruppe synth, [Windows-Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53132236690)

## Blockiert

In den Feature-Branch gemergt. Es fehlt die Zeitmessung am Windows-Rechner durch den Nutzer, davon hängen Task 03 bis 06 ab.

Abweichung vom Design: Das grobe Raster über die ganze Scheibe läuft immer mit, auch bei brauchbaren Achsen. So bleibt die zweite Messung unabhängiger von den Regeln.
