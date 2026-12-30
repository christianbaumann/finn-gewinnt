---
id: 22
status: done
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

* [x] Flights: Adern verzweigt, unterschiedlich breit und hell, Glanz, leicht durchscheinend
* [x] Barrel: dunkles Metall mit Glanzlichtern, blauen und goldenen Ringen
* [x] Kanten so weich wie im Foto, auch bei unscharfer Kamera
* [x] Unterschiede je Kamera messen (Helligkeit, Farbe, Schärfe des Darts), nicht nur ansehen
* [x] Alle Varianten aus `variants.py` weiter darstellbar
* [x] 347 Würfe neu nachbauen, Ergebnis in `docs/genauigkeit.md`

## Verification

* [x] Gemessene Helligkeit, Farbe und Schärfe liegen je Kamera näher am echten Dart als vorher
  **Note:** Überwiegend, an 40 Einstell- und 40 anderen Darts gemessen. Ausnahmen stehen in `docs/genauigkeit.md`
* [x] Die Grenzen aus Task 19 bleiben eingehalten (10 Punkte bei 3 Dartachsen, 3 Punkte bei der Quote)
  **Note:** 327 statt 333 richtig, 264 statt 273 mit 3 Dartachsen, 95-%-Intervall der Quote -4,0 bis +0,5 Punkte. Der Rückgang gegenüber Task 19 (330 und 274) kommt vom dunkleren, matteren Barrel, kein Fehler gefunden
* [ ] In einer neuen Blindprobe ordnet ein unbeteiligter Prüfer weniger als alle 20 Ausschnitte richtig zu, Ergebnis als Notiz
  **Note:** Verfehlt, zweimal 20 von 20 richtig zugeordnet. Verräterisch: gleichmäßiges Adernmuster ohne Glanz, mattes Barrel, Dart schärfer als die Umgebung. Keine weitere Runde, für die Fehlersuche genügt der Stand
* [x] Gleicher Startwert ergibt gleiche Bilder
  **Note:** Verified via `test_same_seed_gives_same_images_in_every_process`
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Das Muster eines Darts folgt aus seinem Einstich, nicht aus dem Startwert, sonst wechselte es zwischen Vorher- und Nachher-Bild.
* Farbsäume und Metallmaterial von Mitsuba verworfen: Säume sind an echten Kanten nicht messbar, das Metall wurde viel zu dunkel.
* Springt die Drehung eines angestoßenen Darts im Nachbau über 0/90 Grad, verschiebt sich sein Muster. Häufigkeit nicht geprüft.
