---
id: 02
dependencies: []
---

# Task 02: Auf neue Version hinweisen

**Ergebnis:** Die installierte App zeigt auf der Spielseite ihre Version und bei neuerem Release einen Link; aus dem Repo gestartet fragt nichts bei GitHub an.

## References

* `design.md#hinweis-auf-neue-version`
* neu: `src/finn_gewinnt/web/version_app.py`, `web/static/version.js`, `tests/test_version.py`
* `web/live_app.py` (`create_live_app`), `web/static/live.html`
* Vorbild: `web/mode_app.py`
* `tests/test_browser.py`
* Voraussetzung: `2026-12-31-one-ui` ist in `main`
* Feature-Dateien: keine

## Work

* [ ] `GET /api/version`: `{"version": str | null, "update": {"version", "url"} | null}`, ohne `FINN_GEWINNT_INSTALLED` beides `null`
* [ ] Neuestes Release über die GitHub-API (Standardbibliothek, keine neue Abhängigkeit), Tag `v<Version>`, mit Zeitlimit, einmal je Programmlauf
* [ ] Ohne Netz, ohne Release oder bei unerwarteter Antwort: kein Hinweis, Eintrag ins Terminal
* [ ] `version.js` zeigt Version und Link
* [ ] `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [ ] Neueres Release: Link auf der Spielseite. Gleiches oder älteres: nur die Version
* [ ] `0.10.0` gilt als neuer als `0.9.0`
* [ ] Ohne die Variable geht keine Anfrage nach außen und die Seite sieht aus wie bisher
* [ ] Die Seite funktioniert, wenn GitHub nicht antwortet
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
