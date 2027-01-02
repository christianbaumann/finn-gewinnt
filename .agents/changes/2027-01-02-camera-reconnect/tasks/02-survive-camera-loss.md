---
status: done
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

* [x] `LiveCameras.survive_loss()`: eine Kamera ohne neues Bild seit `READ_TIMEOUT_S` liefert Schwarzbilder in Bildgröße mit aktuellem Zeitstempel
* [x] Eine ausgefallene Kamera bremst `read()` danach nicht mehr, sind alle ausgefallen, dreht `read()` nicht ungebremst
* [x] Liefert dieselbe Kamera wieder Bilder, zählen diese wieder
* [x] `_play` ruft `survive_loss()` nach der Zuordnung auf
* [x] Doku: Ausfall einer Kamera stoppt die anderen nicht

## Verification

* [x] Fake-Capture hört auf zu liefern: `read()` gibt für sie Schwarzbilder, für die anderen weiter Bilder im normalen Takt

  **Note:** `test_lost_camera_delivers_black_images_and_does_not_slow_the_others` (`tests/test_live.py`), samt Rückkehr.
* [x] Sind alle ausgefallen, liefert `read()` höchstens im Takt von `FRAME_RATE`

  **Note:** `test_all_cameras_lost_are_paced_at_the_frame_rate`.
* [x] Ohne `survive_loss()` wirft `read()` wie bisher `CameraReadError`

  **Note:** `test_lost_camera_is_an_error_without_survive_loss`.
* [x] `close()` kehrt auch bei hängendem `read()` zurück

  **Note:** `test_close_returns_while_a_camera_hangs`.
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei

  **Note:** Windows-Lauf 53282741085 auf 5823483: 104 Tests grün; Ruff lokal fehlerfrei.
* [ ] Handtest am Windows-Rechner: `cameras`, `measure`, kurz `live` (manual testing required)
