---
id: 01
dependencies: []
---

# Task 01: Ansage "Please check your dart" einsprechen

**Ergebnis:** Die Ansage-Datei `check-dart.mp3` liegt vor.

## References

* `design.md#meldungen`
* `tools/cut_calls.py` (`CALLS`), `tools/speak_calls.py`, `web/static/ansagen/`
* `tests/test_cut_calls.py`, `docs/ansagen.md`
* Vorher: `2027-01-02-cricket-clock` ist gemergt, dessen Task 02 ergänzt dieselbe Liste
* Feature-Dateien: keine

## Work

* [ ] Eintrag `check-dart` ("Please check your dart") in `CALLS`
* [ ] Mit `uv run tools/speak_calls.py check-dart` sprechen und schneiden
* [ ] Sprechliste, Anzahl und Namen in `docs/ansagen.md` nachführen

## Verification

* [ ] Für jeden Eintrag in `CALLS` liegt genau eine MP3 vor
* [ ] Bestehende MP3 sind unverändert
* [ ] Von Hand angehört: die neue Datei ist verständlich
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
