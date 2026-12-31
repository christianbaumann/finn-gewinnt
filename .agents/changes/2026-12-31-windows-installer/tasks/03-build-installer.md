---
id: 03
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

* [ ] `requires-python` auf `>=3.11,<3.15`, `uv.lock` neu, `windows.yml` und Bau mit 3.14
* [ ] Bauskript: embeddable package mit Prüfsumme laden, Laufzeit-Abhängigkeiten aus `uv.lock` und Projekt-Wheel nach `Lib\site-packages`, `._pth` anpassen
* [ ] `.iss`: Deutsch, je Nutzer nach `%LOCALAPPDATA%\Programs\finn-gewinnt`, Verknüpfungen Desktop und Startmenü auf `python.exe -I -m finn_gewinnt.desktop`, Version aus `pyproject.toml`
* [ ] Update ersetzt den Programmordner vollständig und schließt die laufende App; Datenordner bleibt
* [ ] `LICENSE` (MIT); Lizenztexte von Python und Bibliotheken sind im Paket
* [ ] `icon.svg` aus dem Änderungsordner unverändert übernehmen, daraus `.ico` (16 bis 256 px) und Favicon
* [ ] `installer.yml` (Push auf `20*`, von Hand): bauen, still installieren, installiert `finn_gewinnt.cli start --simulate`, `/api/mode` und `/` abfragen, Installer als Artefakt
* [ ] `CLAUDE.md` (Aufbau) ergänzen

## Verification

* [ ] Alle Tests laufen unter 3.14 grün
* [ ] Workflow-Lauf auf dem Feature-Branch ist grün, das Artefakt ist der Installer
* [ ] Der Lauf schlägt fehl, wenn eine Laufzeit-Abhängigkeit im Paket fehlt
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
