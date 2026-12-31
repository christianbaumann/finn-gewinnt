---
id: 02
status: done
dependencies: []
---

# Task 02: Ansagen für Ausfall und Rückkehr erzeugen

**Ergebnis:** Die Ansagen "Camera one/two/three is black" und "... is back" liegen als MP3 in der Stimme der übrigen Ansagen vor.

## References

* `design.md#ansagen-über-den-vorhandenen-weg`
* `docs/ansagen.md`
* Geändert: `tools/cut_calls.py`, `src/finn_gewinnt/web/static/ansagen/`, `docs/ansagen.md`, `tests/test_cut_calls.py`
* Feature-Files: keine

## Work

* [x] `CALLS` um `camera-1-black`, `camera-2-black`, `camera-3-black`, `camera-1-back`, `camera-2-back`, `camera-3-back` ergänzen (Schnittstelle für Task 03), Text mit ausgeschriebener Zahl
* [x] Nur die 6 neuen mit `uv run tools/speak_calls.py` sprechen und mit `tools/cut_calls.py` schneiden, die 176 vorhandenen Dateien bleiben unverändert
* [x] Sprechliste und Anzahl (182) in `docs/ansagen.md` nachziehen
* [x] Erwartete Namen in `test_cut_calls.py` anpassen

## Verification

* [x] 6 neue MP3 mit den Namen oben, `git status` zeigt keine geänderten alten
* [x] Jede Datei angehört: Text und Nummer stimmen
  **Note:** Per Spracherkennung (Whisper) geprüft, nicht von Hand angehört; Klang der Stimme noch offen.
* [x] `test_cut_calls.py` und Ruff ohne Fehler
