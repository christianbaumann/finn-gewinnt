---
id: 14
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

* [ ] Optionale Abhängigkeitsgruppe `synth` mit Mitsuba, nicht Teil der Standardinstallation
* [ ] `tools.synth` in den Tests importierbar machen (`pythonpath` für pytest), auch für die Tasks 15 bis 20
* [ ] `DartSpec` und `Placement` in `model.py` wie im Design
* [ ] `dart_mesh.py`: Körper aus Spitze, Barrel, Schaft und 4 Flights, Einstich im Ursprung
* [ ] Referenzdart als `DartSpec`, Maße und Muster aus den Kamerabildern geschätzt
* [ ] Tests; was Mitsuba braucht, wird ohne die Gruppe `synth` übersprungen

## Verification

* [ ] Länge, Barreldicke und Flightbreite des Körpers entsprechen dem `DartSpec`
* [ ] Ein anderer `DartSpec` ergibt sichtbar andere Maße und Farben
* [ ] Der gerenderte Referenzdart ist neben den Bildern aus `throw-01` als derselbe Typ erkennbar
* [ ] Renderzeit je Bild in 1280x720 ist gemessen und als Notiz festgehalten
* [ ] `uv sync` ohne die Gruppe installiert Mitsuba nicht, die Tests laufen dann trotzdem
* [ ] Alle Tests und der Linter laufen fehlerfrei
