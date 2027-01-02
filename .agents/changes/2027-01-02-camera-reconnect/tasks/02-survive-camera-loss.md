---
id: 02
dependencies: []
---

# Task 02: Ausfall einer Kamera hält die übrigen nicht an

**Ergebnis:** Liefert in `live` eine Kamera keine Bilder mehr, läuft die Erkennung mit den übrigen weiter, die ausgefallene wird wie eine schwarze gemeldet. `measure`, `snapshot` und die Kalibrierung verhalten sich wie bisher.

## References

* `../design.md#ausfall-in-livecameras-als-schwarzbild`, `../design.md#schnittstellen`, `../design.md#hängendes-gerät-aufgeben`
* `src/finn_gewinnt/cameras/live.py`: `LiveCameras.read`, `_Reader`
* `src/finn_gewinnt/cli.py`: `_play`
* `tests/test_live.py` (`FakeCapture`), `tests/test_live_start.py` (ersetzt `LiveCameras`)
* `docs/bedienung.md`, Abschnitt "Neustart, verrutschte und schwarze Kamera"
* Feature-Dateien: keine

## Work

* [ ] `LiveCameras.survive_loss()`: eine Kamera ohne neues Bild seit `READ_TIMEOUT_S` liefert Schwarzbilder in Bildgröße mit aktuellem Zeitstempel
* [ ] Eine ausgefallene Kamera bremst `read()` danach nicht mehr, sind alle ausgefallen, dreht `read()` nicht ungebremst
* [ ] Liefert dieselbe Kamera wieder Bilder, zählen diese wieder
* [ ] `_play` ruft `survive_loss()` nach der Zuordnung auf
* [ ] Doku: Ausfall einer Kamera stoppt die anderen nicht

## Verification

* [ ] Fake-Capture hört auf zu liefern: `read()` gibt für sie Schwarzbilder, für die anderen weiter Bilder im normalen Takt
* [ ] Sind alle ausgefallen, liefert `read()` höchstens im Takt von `FRAME_RATE`
* [ ] Ohne `survive_loss()` wirft `read()` wie bisher `CameraReadError`
* [ ] `close()` kehrt auch bei hängendem `read()` zurück
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
* [ ] Handtest am Windows-Rechner: `cameras`, `measure`, kurz `live`
