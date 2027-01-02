---
id: 08
status: open
dependencies: []
---

# Task 08: Weitere Darts in derselben Änderung finden

**Ergebnis:** Der 3D-Dart findet in einer Änderung mehrere Darts und erfindet bei einzelnen fast nie einen weiteren. Die Erkennung nutzt es noch nicht.

## References

* `design.md#mehrere-darts-je-ereignis`
* `src/finn_gewinnt/vision/dart_fit.py` (Code aus Task 01 liegt im Feature-Branch), `tests/test_dart_fit.py`
* `tools/measure_time.py`, `tests/test_measure_time.py`
* Nur lesen: `prototype/two_darts.py` (`without`, `search`)
* `docs/genauigkeit.md`
* Feature-Dateien: keine

Risiko: Reißt der 3D-Dart die Zeitgrenze aus Task 01, entfällt auch dieser Task. Er läuft trotzdem vorher, damit der Windows-Termin die zusätzliche Suche mitmisst.

## Work

* [ ] `fit_darts` neben `fit_dart`: gefundenen Dart ausblenden, im Rest weitersuchen, höchstens `limit` Darts, nach Deckung sortiert
* [ ] Ohne genug restliche Änderung keine zweite Suche
* [ ] `measure_time.py` weist die Suche nach weiteren Darts getrennt aus
* [ ] Messwerte in `genauigkeit.md`

## Verification

* [ ] 15 Doppelwürfe: mindestens 23 von 30 Darts richtig
* [ ] Erfundene Darts: höchstens 3 bei 347 alten, 0 bei 84 neuen einzelnen
* [ ] Künstliche Doppelwürfe, die nie zum Einstellen dienten: Quote als Notiz
* [ ] `fit_dart` liefert dieselben Ergebnisse wie vorher
* [ ] Zusätzliche Zeit am Mac als Notiz, bei Einzel- und Doppelwürfen
* [ ] `test_dart_fit.py`, `test_measure_time.py` und Ruff ohne Fehler
