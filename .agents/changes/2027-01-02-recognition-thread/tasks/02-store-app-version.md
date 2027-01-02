---
id: 02
dependencies: []
---

# Task 02: Codestand in Aufnahmen speichern

**Ergebnis:** Jede gespeicherte Aufnahme nennt den Codestand, der sie erzeugt hat, auch ob es die installierte App war.

## References

* `design.md#gespeicherte-werte`, `design.md#zeiten-und-version-speichern`
* Neu: `src/finn_gewinnt/app_info.py`, `tests/test_app_info.py`
* `src/finn_gewinnt/storage.py` (`save_turn`), `tests/test_storage.py`
* Nur lesen: `src/finn_gewinnt/web/version_app.py`, `desktop.py` (`FINN_GEWINNT_INSTALLED`)
* Feature-Dateien: keine

## Work

* [ ] `app_info` liefert Version, `installed` und den Commit, je Programmlauf einmal ermittelt
* [ ] Commit nur beim Start aus dem Repo. Ohne Git oder Repo bleibt er `null`, ohne Fehler und ohne Konsolenfenster unter Windows
* [ ] `save_turn` schreibt `app` in `meta.json`

## Verification

* [ ] Start aus dem Repo: Version und Commit stehen in `meta.json`
* [ ] Mit `FINN_GEWINNT_INSTALLED`: `installed` ist `true`, `commit` ist `null`
* [ ] Ohne Git: Speichern klappt
* [ ] Aufnahmen ohne `app` laden wie bisher
* [ ] `test_app_info.py`, `test_storage.py`, `test_accuracy.py` und Ruff ohne Fehler
