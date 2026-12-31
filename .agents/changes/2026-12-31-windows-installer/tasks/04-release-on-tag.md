---
id: 04
dependencies:
- 01
- 03
---

# Task 04: Release per Tag mit Anleitung

**Ergebnis:** Ein Tag `v<Version>` veröffentlicht den geprüften Installer als GitHub-Release; die README erklärt Installieren ohne Vorkenntnisse.

## References

* `design.md#release-über-github`
* `design.md#erst-unsigniert-dann-signpath`
* `design.md#erste-version-010`
* `.github/workflows/installer.yml`
* `README.md`
* Feature-Dateien: keine

## Work

* [ ] CI-Prüfung der installierten App auf `finn_gewinnt.desktop` umstellen
* [ ] Release bei Tag `v*`: Abbruch, wenn Tag und Version aus `pyproject.toml` abweichen; Schreibrecht nur für diesen Job
* [ ] README "Installation unter Windows": Download, SmartScreen-Warnung, Smart App Control, Kamerafreigabe, Datenordner, Update, Deinstallieren

## Verification

* [ ] Lauf von Hand: Installation und `desktop --simulate` sind grün, kein Release entsteht
* [ ] Abweichender Tag bricht ab (als Test der Prüfung, ohne Tag zu pushen)
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün
