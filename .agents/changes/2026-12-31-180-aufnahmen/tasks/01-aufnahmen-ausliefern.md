---
id: 01
dependencies: []
---

# Task 01: Echte Aufnahmen ausliefern

**Ergebnis:** Der Server listet und liefert die 180-Clips aus `data/ansagen-echt/`, im Kamerabetrieb und in der Simulation.

## References

* `design.md#quelle`
* `design.md#betroffen`
* `design.md#ablage-außerhalb-von-git`
* `src/finn_gewinnt/web/live_app.py`: `create_live_app`
* `src/finn_gewinnt/web/server.py`: `serve_simulation`, `create_session_app`, `serve_live`
* `src/finn_gewinnt/cli.py`: `DATA_DIR`, `_play`, `_start`
* `tests/test_web.py`, `tests/test_cli.py`, `tests/test_live_start.py`
* `docs/ansagen.md`, `CLAUDE.md`
* Feature-Dateien: keine

## Work

* [ ] `create_live_app` bekommt den Ordner der Aufnahmen (optional): `GET /api/recordings` liefert die Namen `180-*.mp3` als sortierte Liste, `GET /ansagen-echt/{name}` nur gelistete Dateien
* [ ] `cli.py` übergibt `DATA_DIR / "ansagen-echt"` über `server.py`, auch an die Simulation
* [ ] Tests für beide Routen und das Durchreichen
* [ ] `docs/ansagen.md`: Ablage, Namensmuster, Zuschnitt mit `ffmpeg`, Kopieren auf den Windows-Rechner; `CLAUDE.md`: Ablage
* [ ] Die 2 Clips (ohne `180-1`) nach `design.md#quelle` in `data/ansagen-echt/` des Haupt-Checkouts schneiden, nicht committen

## Verification

* [ ] Mit 3 Dateien im Ordner nennt `/api/recordings` genau diese, jede ist abrufbar
* [ ] Ohne Ordner oder ohne Ordnerangabe: leere Liste, kein Fehler
* [ ] Nicht gelistete Namen (andere Datei im Ordner, Pfad nach außen) ergeben 404
* [ ] In der Simulation kommt die Liste aus `data/ansagen-echt/`, nicht aus `data/simulation/`
* [ ] Die 2 Clips liegen im Haupt-Checkout, `git status` zeigt sie nicht
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
