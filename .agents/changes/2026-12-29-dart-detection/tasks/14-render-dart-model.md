---
id: 14
status: done
dependencies: []
---

# Task 14: Dartmodell rendern

Ein Steeldart mit einstellbaren Maßen und Farben lässt sich fotorealistisch rendern. Damit ist geklärt, ob Mitsuba auf dem Mac taugt.

## References

* `synthetic-throws.md#dartmodell`
* `synthetic-throws.md#schnittstellen`
* `synthetic-throws.md#mitsuba-als-renderer`
* Neu: `tools/synth/model.py`, `tools/synth/dart_mesh.py`, `tests/test_synth_dart_mesh.py`
* `pyproject.toml`, `uv.lock`
* `tests/fixtures/throw-01/`: Bilder des Referenzdarts
* [Mitsuba-Dokumentation](https://mitsuba.readthedocs.io/)
* Feature-Dateien: keine

## Work

* [x] Optionale Abhängigkeitsgruppe `synth` mit Mitsuba, nicht Teil der Standardinstallation
* [x] `tools.synth` in den Tests importierbar machen (`pythonpath` für pytest), auch für die Tasks 15 bis 20
* [x] `DartSpec` und `Placement` in `model.py` wie im Design
* [x] `dart_mesh.py`: Körper aus Spitze, Barrel, Schaft und 4 Flights, Einstich im Ursprung
* [x] Referenzdart als `DartSpec`, Maße und Muster aus den Kamerabildern geschätzt
* [x] Tests; was Mitsuba braucht, wird ohne die Gruppe `synth` übersprungen

## Verification

* [x] Länge, Barreldicke und Flightbreite des Körpers entsprechen dem `DartSpec`
  **Note:** Verified via `test_body_matches_spec`
* [x] Ein anderer `DartSpec` ergibt sichtbar andere Maße und Farben
  **Note:** Verified via Rendertests in `tests/test_synth_dart_mesh.py`, je nur eine Farbe oder ein Muster geändert
* [x] Der gerenderte Referenzdart ist neben den Bildern aus `throw-01` als derselbe Typ erkennbar
  **Note:** Render neben cam2 und cam3 aus `throw-01` gelegt und angesehen. Urteil des Nutzers folgt in Task 19
* [x] Renderzeit je Bild in 1280x720 ist gemessen und als Notiz festgehalten
  **Note:** M4 Max, ein Dart, ohne Szenenaufbau: `scalar_rgb` 0,4 s (16 spp), 1,3 bis 1,5 s (64 spp), 5 bis 6 s (256 spp); `metal_ad_rgb` 0,2 bis 0,3 s (64 spp); `llvm_ad_rgb` 2,5 s (64 spp). Mitsuba taugt auf dem Mac
* [x] `uv sync` ohne die Gruppe installiert Mitsuba nicht, die Tests laufen dann trotzdem
  **Note:** Nach `uv sync` fehlt Mitsuba, 7 Tests werden übersprungen
* [x] Alle Tests und der Linter laufen fehlerfrei
