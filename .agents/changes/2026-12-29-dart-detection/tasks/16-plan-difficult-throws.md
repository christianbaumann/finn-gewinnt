---
id: 16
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

* [ ] Je Problemfall eine Verteilung für 3 `Placement`, Grenzen als benannte Konstanten
* [ ] Verdeckung über übergebene Kamerapositionen prüfen, ohne Abhängigkeit von `camera.py`
* [ ] Angestoßener Dart: Lage vorher und nachher
* [ ] Wie echt: Einstiche und Abstände aus den bestätigten Aufnahmen, Neigung geschätzt aus den gefundenen Achsen; Ordner als Argument. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [ ] Körper dürfen sich nicht durchdringen
* [ ] Tests

## Verification

* [ ] Jeder Wurf erfüllt die Bedingung seines Problemfalls
* [ ] Gleicher Startwert ergibt gleiche Würfe, ein anderer andere
* [ ] Abstände und Felder der wie echt verteilten Würfe passen zu den 347 echten, Vergleich als Notiz
* [ ] Kein Dart steckt in einem anderen
* [ ] Alle Tests und der Linter laufen fehlerfrei
