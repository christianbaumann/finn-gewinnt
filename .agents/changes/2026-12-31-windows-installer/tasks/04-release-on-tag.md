---
id: 04
status: done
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

* [x] CI-Prüfung der installierten App auf `finn_gewinnt.desktop` umstellen
* [x] Release bei Tag `v*`: Abbruch, wenn Tag und Version aus `pyproject.toml` abweichen; Schreibrecht nur für diesen Job
* [x] README "Installation unter Windows": Download, SmartScreen-Warnung, Smart App Control, Kamerafreigabe, Datenordner, Update, Deinstallieren

## Verification

* [x] Lauf von Hand: Installation und `desktop --simulate` sind grün, kein Release entsteht
* [x] Abweichender Tag bricht ab (als Test der Prüfung, ohne Tag zu pushen)
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` sind grün

## Notes

* Verifiziert: `tests/test_installer.py` (Tag-Prüfung), Windows-Lauf 52958116049, Installer-Lauf 52958366285 (Push statt von Hand, da `installer.yml` noch nicht in `main`; `release` übersprungen)
* Der Release-Job ist erst mit dem ersten echten Tag erprobt
* Der Tag-Lauf fährt die Testsuite nicht: nur einen `main`-Commit mit grünem PR taggen
