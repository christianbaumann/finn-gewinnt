---
id: 01
dependencies: []
---

# Task 01: Clips ins Repo aufnehmen

**Ergebnis:** Die 2 Clips sind Teil der Anwendung, die Spielseite nutzt sie ohne Zutun.

## References

* `design.md#quelle`
* `design.md#betroffen`
* `design.md#clips-im-repo`
* `src/finn_gewinnt/web/static/calls.js`
* `tests/test_web.py`, `tests/test_browser.py`
* `docs/ansagen.md`, `docs/bedienung.md`, `README.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `180-2.mp3` und `180-3.mp3` nach `web/static/ansagen-echt/`, committet
* [ ] `calls.js`: feste Liste statt `api/recordings`
* [ ] Tests anpassen
* [ ] Doku: Herkunft und Zuschnitt; keine Ablage unter `data/` mehr

## Verification

* [ ] Beide Clips werden ausgeliefert, auch in der Simulation
* [ ] Ein Browsertest spielt die echten Dateien ohne nachgestellte Route
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
