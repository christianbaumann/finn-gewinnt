---
id: 02
dependencies: []
---

# Task 02: Neue Ansagen einsprechen

**Ergebnis:** Die Ansage-Dateien für Marks und Ziele liegen vor: `no-marks`, `marks-1` bis `marks-9`, `double`, `triple`, `inner`, `outer`, `bull`.

## References

* `design.md#ansagen`
* `tools/cut_calls.py` (`CALLS`), `tools/speak_calls.py`, `web/static/ansagen/`
* `tests/test_cut_calls.py`, `docs/ansagen.md`
* Feature-Dateien: keine

## Work

* [ ] 15 Einträge in `CALLS`: "No marks", "One mark", "Two marks" bis "Nine marks", "Double", "Triple", "Inner", "Outer", "Bull"
* [ ] Mit `uv run tools/speak_calls.py` nur die neuen sprechen und schneiden
* [ ] Sprechliste und Anzahl in `docs/ansagen.md` nachführen

## Verification

* [ ] Für jeden Eintrag in `CALLS` liegt genau eine MP3 vor
* [ ] Bestehende MP3 sind unverändert
* [ ] Von Hand angehört: jede neue Datei ist verständlich und passt zum Namen
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
