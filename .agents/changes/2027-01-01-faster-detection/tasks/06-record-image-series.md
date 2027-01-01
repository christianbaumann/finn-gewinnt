---
id: 06
status: open
dependencies: []
---

# Task 06: Bildserien echter Würfe aufnehmen

**Ergebnis:** Ein Wurf oder eine Handbewegung liegt Bild für Bild mit Zeiten und Sollfeld vor.

## References

* PR 2, Feature-Branch `2027-01-01-faster-detection-quiet`
* `design.md#bildserien`
* `design.md#ruhezeit-erst-nach-messung-ändern`
* Neu: `tools/record_series.py`, `tests/test_record_series.py`
* `docs/bedienung.md`
* Nur lesen: `tools/record.py` (geführte Aufnahme), `storage.py` (`save_frames`), `cameras/live.py` (`LiveCameras`), `vision/dart_axis.py` (`change_mask`)
* Feature-Dateien: keine

## Work

* [ ] Geführt: leere Scheibe aufnehmen, dann je Serie Enter, 5 s werfen, Feld eingeben (leer bei reiner Handbewegung), letzte Serie verwerfen möglich
* [ ] Während der Aufnahme nur sammeln, erst danach kürzen und speichern
* [ ] Format nach `design.md#bildserien`, volle Bilder (`crop=False`)
* [ ] Ohne Bewegung nichts speichern und es sagen
* [ ] Anleitung in `bedienung.md`: Darts 1 bis 3, Hand im Bild, Dart ziehen, wackelnder Dart

## Verification

* [ ] Mit Fake-Quelle: gespeicherte Bilder gleichen den gelieferten Pixel für Pixel, Zeiten stimmen je Kamera
* [ ] Gekürzt auf 0,5 s vor bis 1 s nach der Bewegung, am Rand der Aufnahme auch weniger
* [ ] `ReplaySource` liest jedes Bild der Serie
* [ ] Abbruch beim Speichern hinterlässt keine Serie, die als vollständig gilt
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
