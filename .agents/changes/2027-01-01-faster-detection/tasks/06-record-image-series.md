---
id: 06
status: done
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

* [x] Geführt: leere Scheibe aufnehmen, dann je Serie Enter, 5 s werfen, Feld eingeben (leer bei reiner Handbewegung), letzte Serie verwerfen möglich
* [x] Während der Aufnahme nur sammeln, erst danach kürzen und speichern
* [x] Format nach `design.md#bildserien`, volle Bilder (`crop=False`)
* [x] Ohne Bewegung nichts speichern und es sagen
* [x] Anleitung in `bedienung.md`: Darts 1 bis 3, Hand im Bild, Dart ziehen, wackelnder Dart

## Verification

* [x] Mit Fake-Quelle: gespeicherte Bilder gleichen den gelieferten Pixel für Pixel, Zeiten stimmen je Kamera
  * **Note:** `tests/test_record_series.py`, dazu Lauf mit `LiveCameras` und Fake-Kameras, eine davon halb so schnell
* [x] Gekürzt auf 0,5 s vor bis 1 s nach der Bewegung, am Rand der Aufnahme auch weniger
  * **Note:** `tests/test_record_series.py`
* [x] `ReplaySource` liest jedes Bild der Serie
  * **Note:** `tests/test_record_series.py`, 36 Bildsätze aus dem Lauf mit Fake-Kameras gelesen
* [x] Abbruch beim Speichern hinterlässt keine Serie, die als vollständig gilt
  * **Note:** `tests/test_record_series.py` mit Schreibfehler und Strg+C
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** Mac und [Windows](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53134294338)

## Abweichungen und Offenes

- "Kein neuer Dart" braucht die Eingabe `-`, leeres Enter fragt erneut: Ein versehentliches Enter hätte den Wurf sonst als Handbewegung gespeichert
- Aufruf als Modul: `uv run python -m tools.record_series`
- Kameras werden wie in `live` am Bild zugeordnet, eine verrutschte Kamera bricht ab
- Die Prüfung auf eine leere Scheibe übersah 26 von 118 steckenden Darts, auch in `tools/record.py`. Dort mit behoben
- [ ] Probeserie mit echten Kameras am Windows-Rechner (manual testing required), erster Schritt von Task 08
