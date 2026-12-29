---
id: 01
dependencies: []
---

# Task 01: Drei Kameras gleichzeitig aufnehmen

Ein Befehl nimmt mit 3 Kameras gleichzeitig auf und misst, ob sie stabil laufen. Bilder lassen sich speichern und ohne Kameras wiedergeben.

## References

* `design.md#ausgangslage`
* `design.md#struktur`
* `design.md#schnittstellen`
* `design.md#risiken`

## Work

* [x] Projekt mit `uv`, `pytest` und `ruff` anlegen, Paket `src/finn_gewinnt/`, `.gitignore` mit Ordner `data/` für Rohbilder
* [x] `FrameSource` und `FrameSet` definieren, `LiveCameras` in `cameras/live.py` umsetzen: 1280x720, 30 fps, alle 3 Kameras parallel
* [x] `ReplaySource` in `cameras/replay.py` für gespeicherte Bilder, inklusive Zuschnitt-Versatz aus `meta.json`
* [x] Befehle in `cli.py`: Kameras auflisten, Bildrate und Aussetzer messen, Bildsatz nach `data/` speichern
* [x] Verständliche Fehler bei fehlender Kamera und fehlender macOS-Kamerafreigabe
* [x] `README.md` (Einrichtung, Befehle) und `CLAUDE.md` (nur Agentenhinweise, Verweis auf README) anlegen

## Verification

* [x] Messung über 30 s mit allen 3 Kameras zeigt Bildrate, Aussetzer und Zeitversatz pro Kamera
  **Note:** 30-s-Messung an den echten Kameras mit `finn-gewinnt measure`. Versatz bis 10 ms.
* [x] Jede Kamera liefert mindestens 25 fps ohne Abbruch. Sonst anhalten, Ergebnis melden und Aufbau klären, bevor andere Tasks starten
  **Note:** 30,0 fps je Kamera, 0 Lesefehler, max. Lücke 76 ms, 10 bis 12 einzelne Aussetzer in 30 s.
* [x] `ReplaySource` liest `tests/fixtures/throw-01/` und liefert Bilder in Originalkoordinaten
  **Note:** `tests/test_replay.py::test_delivers_fixture_in_original_coordinates`
* [x] Eine fehlende Kamera ergibt eine klare Meldung, keinen Stacktrace
  **Note:** `tests/test_cli.py::test_missing_camera_gives_message_without_stacktrace`, zusätzlich `measure --cameras 0 1 9`.
* [x] Rohbilder in `data/` erscheinen nicht in `git status`
  **Note:** `git status` nach echtem `snapshot` nach `data/`.
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 21 Tests, `ruff check`, `ruff format --check`.
