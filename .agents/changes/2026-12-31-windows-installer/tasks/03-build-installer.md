---
id: 03
status: done
dependencies: []
---

# Task 03: Installer im CI bauen

**Ergebnis:** GitHub Actions baut `finn-gewinnt-setup.exe` mit eigenem Icon; still installiert läuft die Simulation auf einem Windows-Rechner ohne das Repo.

## References

* `design.md#ablauf`
* `design.md#eingebettetes-python-mit-inno-setup`
* `design.md#python-314`
* `design.md#installation-je-nutzer`
* `design.md#lizenz-mit`
* `design.md#icon-objektiv--scheibe`
* neu: `tools/installer/` (Bauskript, `.iss`, `icon.svg`, `.ico`), `.github/workflows/installer.yml`, `LICENSE`, `web/static/favicon.ico`
* `pyproject.toml`, `uv.lock`, `.github/workflows/windows.yml`, `.gitignore`
* `tests/test_installer.py`
* Voraussetzung: `2026-12-31-one-ui` ist in `main`; Vorlage `icon.svg` im Änderungsordner
* Feature-Dateien: keine

## Work

* [x] `requires-python` auf `>=3.11,<3.15`, `uv.lock` neu, `windows.yml` und Bau mit 3.14
* [x] Bauskript: embeddable package mit Prüfsumme laden, Laufzeit-Abhängigkeiten aus `uv.lock` und Projekt-Wheel nach `Lib\site-packages`, `._pth` anpassen
* [x] `.iss`: Deutsch, je Nutzer nach `%LOCALAPPDATA%\Programs\finn-gewinnt`, Verknüpfungen Desktop und Startmenü auf `python.exe -I -m finn_gewinnt.desktop`, Version aus `pyproject.toml`
* [x] Update ersetzt den Programmordner vollständig und schließt die laufende App; Datenordner bleibt
* [x] `LICENSE` (MIT); Lizenztexte von Python und Bibliotheken sind im Paket
* [x] `icon.svg` aus dem Änderungsordner unverändert übernehmen, daraus `.ico` (16 bis 256 px) und Favicon
* [x] `installer.yml` (Push auf `20*`, von Hand): bauen, still installieren, installiert `finn_gewinnt.cli start --simulate`, `/api/mode` und `/` abfragen, Installer als Artefakt
* [x] `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [x] Alle Tests laufen unter 3.14 grün
* [x] Workflow-Lauf auf dem Feature-Branch ist grün, das Artefakt ist der Installer
* [x] Der Lauf schlägt fehl, wenn eine Laufzeit-Abhängigkeit im Paket fehlt
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün

## Notes

* Verifiziert: `tests/test_installer.py`, ganze Suite unter 3.14 (Windows-Lauf 52956371543), Installer-Lauf 52956371992 (bauen, still installieren, Simulation, Update bei laufender App)
* Fehlende Laufzeit-Abhängigkeit: Lauf bricht beim Import aller Module ab, nicht negativ erprobt
* Abweichung: `[InstallDelete]` löscht `Lib`, `*.dll`, `*.pyd`, `*.zip`, `*._pth` statt ganz `{app}`, damit ein `/DIR=` keine fremden Dateien entfernt
* Zusätzlich `/favicon.ico` in `assign_app.py` und `no_cameras_app.py`
* `test_live_page_shows_darts_and_lost_connection` wackelte einmal (Lauf 52955286692, Wiederholung grün)
