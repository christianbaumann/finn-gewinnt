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

* [ ] Projekt mit `uv`, `pytest` und `ruff` anlegen, Paket `src/finn_gewinnt/`, `.gitignore` mit Ordner `data/` für Rohbilder
* [ ] `FrameSource` und `FrameSet` definieren, `LiveCameras` in `cameras/live.py` umsetzen: 1280x720, 30 fps, alle 3 Kameras parallel
* [ ] `ReplaySource` in `cameras/replay.py` für gespeicherte Bilder, inklusive Zuschnitt-Versatz aus `meta.json`
* [ ] Befehle in `cli.py`: Kameras auflisten, Bildrate und Aussetzer messen, Bildsatz nach `data/` speichern
* [ ] Verständliche Fehler bei fehlender Kamera und fehlender macOS-Kamerafreigabe
* [ ] `README.md` (Einrichtung, Befehle) und `CLAUDE.md` (nur Agentenhinweise, Verweis auf README) anlegen

## Verification

* [ ] Messung über 30 s mit allen 3 Kameras zeigt Bildrate, Aussetzer und Zeitversatz pro Kamera
* [ ] Jede Kamera liefert mindestens 25 fps ohne Abbruch. Sonst anhalten, Ergebnis melden und Aufbau klären, bevor andere Tasks starten
* [ ] `ReplaySource` liest `tests/fixtures/throw-01/` und liefert Bilder in Originalkoordinaten
* [ ] Eine fehlende Kamera ergibt eine klare Meldung, keinen Stacktrace
* [ ] Rohbilder in `data/` erscheinen nicht in `git status`
* [ ] Alle Tests und der Linter laufen fehlerfrei
