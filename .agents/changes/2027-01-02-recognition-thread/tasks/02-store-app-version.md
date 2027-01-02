---
id: 02
status: done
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

* [x] `app_info` liefert Version, `installed` und den Commit, je Programmlauf einmal ermittelt
* [x] Commit nur beim Start aus dem Repo. Ohne Git oder Repo bleibt er `null`, ohne Fehler und ohne Konsolenfenster unter Windows
* [x] `save_turn` schreibt `app` in `meta.json`

## Verification

* [x] Start aus dem Repo: Version und Commit stehen in `meta.json`
  * **Note:** `test_started_from_the_repository_names_version_and_commit`, dazu echter Lauf: Commit gleich HEAD, auch im Worktree
* [x] Mit `FINN_GEWINNT_INSTALLED`: `installed` ist `true`, `commit` ist `null`
  * **Note:** `test_installed_app_has_no_commit`
* [x] Ohne Git: Speichern klappt
  * **Note:** `test_turn_is_saved_without_git`, auch mit hängendem Git (Abbruch nach 5 s)
* [x] Aufnahmen ohne `app` laden wie bisher
  * **Note:** `test_turn_without_app_loads_as_before`
* [x] `test_app_info.py`, `test_storage.py`, `test_accuracy.py` und Ruff ohne Fehler
  * **Note:** Mac und [Windows-Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53283651186). Ruff für `src`, `tests`, `tools`; ohne Pfad meldet es 15 alte Fehler in Prototypen unter `.agents/changes/`

## Notizen

* `live` ermittelt den Stand beim Start, damit ein `git pull` während des Spiels ihn nicht verfälscht
* `commit` nennt keine uncommitteten Änderungen
* Am Windows-Rechner offen: Beim Start blitzt kein Konsolenfenster auf (manual testing required)
