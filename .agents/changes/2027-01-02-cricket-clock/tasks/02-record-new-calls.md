---
id: 02
dependencies: []
status: done
---

# Task 02: Neue Ansagen einsprechen

**Ergebnis:** Die Ansage-Dateien für Marks und Ziele liegen vor: `no-marks`, `marks-1` bis `marks-9`, `double`, `triple`, `inner`, `outer`, `bull`.

## References

* `design.md#ansagen`
* `tools/cut_calls.py` (`CALLS`), `tools/speak_calls.py`, `web/static/ansagen/`
* `tests/test_cut_calls.py`, `docs/ansagen.md`
* Feature-Dateien: keine

## Work

* [x] 15 Einträge in `CALLS`: "No marks", "One mark", "Two marks" bis "Nine marks", "Double", "Triple", "Inner", "Outer", "Bull"
* [x] Mit `uv run tools/speak_calls.py` nur die neuen sprechen und schneiden
* [x] Sprechliste und Anzahl in `docs/ansagen.md` nachführen

## Verification

* [x] Für jeden Eintrag in `CALLS` liegt genau eine MP3 vor
  **Note:** `tests/test_cut_calls.py`
* [x] Bestehende MP3 sind unverändert
  **Note:** Commit-Diff enthält nur neue MP3
* [ ] Von Hand angehört: jede neue Datei ist verständlich und passt zum Namen (manual testing required)
  **Note:** Transkription erkennt 14 von 15; `inner.mp3` allein nicht, auch `outer.mp3` unsicher
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** lokal und Windows-Lauf 53282665929
