---
id: 01
status: done
dependencies: []
---

# Task 01: Clips ins Repo aufnehmen

**Ergebnis:** Die 2 Clips sind Teil der Anwendung, die Spielseite nutzt sie ohne Zutun.

## References

* `design.md#clips`
* `design.md#betroffen`
* `design.md#clips-im-repo`
* `src/finn_gewinnt/web/static/calls.js`
* `tests/test_web.py`, `tests/test_browser.py`
* `docs/ansagen.md`, `docs/bedienung.md`, `README.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [x] `180-2.mp3` und `180-3.mp3` nach `web/static/ansagen-echt/`, committet
* [x] `calls.js`: feste Liste statt `api/recordings`
* [x] Tests anpassen
* [x] Doku: Ablage der Clips; keine Ablage unter `data/` mehr

## Verification

* [x] Beide Clips werden ausgeliefert, auch in der Simulation
* [x] Ein Browsertest spielt die echten Dateien ohne nachgestellte Route
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün

**Notes:** Commits a17c828, 620db42. Verifiziert über `test_every_listed_recording_is_served`, `test_recorded_180_plays_the_shipped_clip` (Windows-Lauf 52949170627, 37 passed).
