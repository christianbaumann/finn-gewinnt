---
id: 08
status: blocked
dependencies:
- 04
- 06
- 07
---

# Task 08: Ruhezeit festlegen

**Ergebnis:** Die kürzeste an echten Würfen sichere Ruhezeit gilt, oder 0,3 s bleibt begründet.

## References

* PR 2, Feature-Branch `2027-01-01-faster-detection-quiet`
* `design.md#pr-2-ruhezeit`
* `design.md#ruhezeit-erst-nach-messung-ändern`
* `src/finn_gewinnt/vision/scene.py` (`QUIET_S`), `tests/test_scene.py`
* `docs/genauigkeit.md`: neuer Abschnitt am Ende
* `CLAUDE.md`
* Werkzeuge: `tools/record_series.py`, `tools/compare_quiet.py`, `tools/time_detection.py` (kommt mit PR 1, vorher `main` in den Branch mergen)
* Daten: `data/series` (neu, nicht in Git)
* Feature-Dateien: keine

## Work

* [ ] Der Nutzer nimmt etwa 40 Serien am Windows-Rechner auf, darunter Hand im Bild und wackelnder Dart
* [ ] `compare_quiet` auswerten, jede Abweichung ansehen
* [ ] Gibt es einen sicheren kleineren Wert: `QUIET_S` ändern, Test zuerst
* [ ] Vorher/Nachher: Fehler an den Serien und Zeit bis zur Anzeige, 0,3 s gegen neuen Wert
* [ ] Ergebnis, auch ein negatives, mit Grenzen in `genauigkeit.md`

## Verification

* [ ] Der neue Wert liest keine Serie anders als 0,3 s
* [ ] Zeit bis zur Anzeige sinkt etwa um die Differenz der Ruhezeiten
* [ ] `test_scene.py`, `test_session.py`, `test_real.py` grün
* [ ] Kurzes Spiel am Windows-Rechner mit Kameras ohne doppelte oder übersehene Darts
* [ ] Bleibt es bei 0,3 s: kein Code geändert, Grund dokumentiert
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün

## Blockiert

Es fehlen die etwa 40 Serien aus Termin 1 am Windows-Rechner: [Anleitung](../../2027-01-01-3d-dart-second-opinion/windows/anleitung.md). Das kurze Spiel gehört zu Termin 2. Hinweise zur Auswertung in Task 07.
