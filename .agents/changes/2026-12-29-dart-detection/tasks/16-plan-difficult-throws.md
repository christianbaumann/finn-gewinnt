---
id: 16
status: done
dependencies:
- 14
---

# Task 16: Schwierige und wie echt verteilte Würfe planen

Aufnahmen mit 3 Darts lassen sich wiederholbar planen: gezielt je Problemfall oder verteilt wie die echten Würfe.

## References

* `synthetic-throws.md#würfe`
* `synthetic-throws.md#drei-viertel-schwierige-würfe`
* Neu: `tools/synth/throws.py`, `tests/test_synth_throws.py`
* `tools/synth/model.py`: `Placement` (nur lesen)
* `src/finn_gewinnt/domain/board.py`: `score_at`, `boundary_distance` (nur lesen)
* `src/finn_gewinnt/storage.py`: `load_turn` (nur lesen)
* Feature-Dateien: keine

## Work

* [x] Je Problemfall eine Verteilung für 3 `Placement`, Grenzen als benannte Konstanten
* [x] Verdeckung über übergebene Kamerapositionen prüfen, ohne Abhängigkeit von `camera.py`
* [x] Angestoßener Dart: Lage vorher und nachher
* [x] Wie echt: Einstiche und Abstände aus den bestätigten Aufnahmen, Neigung geschätzt aus den gefundenen Achsen; Ordner als Argument. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [x] Körper dürfen sich nicht durchdringen
* [x] Tests

## Verification

* [x] Jeder Wurf erfüllt die Bedingung seines Problemfalls
  **Note:** Verified via `tests/test_synth_throws.py`, dazu unabhängig nachgerechnet für 100 Startwerte je Fall und 5 Dartgrößen
* [x] Gleicher Startwert ergibt gleiche Würfe, ein anderer andere
  **Note:** Verified via Tests, auch über getrennte Prozesse
* [x] Abstände und Felder der wie echt verteilten Würfe passen zu den 347 echten, Vergleich als Notiz
  **Note:** 327 echte Darts (nur Aufnahmen mit genau 3 bestätigten) gegen 9000 künstliche, echt / künstlich:
    - Paarabstand 10/50/90 %: 16,9/58,2/158,6 / 18,3/59,0/158,9 mm
    - Ringe einfach/D/T/Bull/daneben: 81,0/6,4/4,9/2,1/5,5 / 81,5/6,6/4,5/2,1/5,3 %
    - Drahtabstand unter 1 mm: 1,2 / 1,2 %, unter 2 mm: 10,1 / 9,8 %
    - Neigung im Median 25 / 24 Grad, aus den Dartachsen geschätzt
* [x] Kein Dart steckt in einem anderen
  **Note:** Verified via Tests und eigenen Dreiecksschnitt über 5618 Paare. Flights dürfen sich untereinander überschneiden, echte geben nach
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* "verdeckt" gilt für den dritten Dart, "angestoßen" für einen Dart je Aufnahme. Die übrigen Darts der Aufnahme sind oft leicht.
* Vorher-Bild von Dart n aus `poses(n-1)`, Nachher-Bild aus `poses(n)`.
