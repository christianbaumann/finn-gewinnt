---
id: 22
dependencies:
- 19
---

# Task 22: Aussehen künstlicher Darts nachbessern

Künstliche Darts sind schwerer von echten zu unterscheiden, damit die Erkennung nicht an Eigenheiten des Renderers angepasst wird. Task 20 erzeugt die Testsätze erst danach.

## References

* `synthetic-throws.md#dartmodell`
* `synthetic-throws.md#echte-würfe-nachbauen`
* `tools/synth/dart_mesh.py`, `tools/synth/compose.py`, `tools/synth/model.py`
* `tests/test_synth_dart_mesh.py`, `tests/test_synth_compose.py`
* `docs/genauigkeit.md`
* Feature-Dateien: keine

## Work

* [ ] Flights: Adern verzweigt, unterschiedlich breit und hell, Glanz, leicht durchscheinend
* [ ] Barrel: dunkles Metall mit Glanzlichtern, blauen und goldenen Ringen
* [ ] Kanten so weich wie im Foto, auch bei unscharfer Kamera
* [ ] Unterschiede je Kamera messen (Helligkeit, Farbe, Schärfe des Darts), nicht nur ansehen
* [ ] Alle Varianten aus `variants.py` weiter darstellbar
* [ ] 347 Würfe neu nachbauen, Ergebnis in `docs/genauigkeit.md`

## Verification

* [ ] Gemessene Helligkeit, Farbe und Schärfe liegen je Kamera näher am echten Dart als vorher
* [ ] Die Grenzen aus Task 19 bleiben eingehalten (10 Punkte bei 3 Dartachsen, 3 Punkte bei der Quote)
* [ ] In einer neuen Blindprobe ordnet ein unbeteiligter Prüfer weniger als alle 20 Ausschnitte richtig zu, Ergebnis als Notiz
* [ ] Gleicher Startwert ergibt gleiche Bilder
* [ ] Alle Tests und der Linter laufen fehlerfrei
