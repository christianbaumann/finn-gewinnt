---
id: 02
status: done
dependencies: []
---

# Task 02: Testsuite auf Windows prüfen

**Ergebnis:** GitHub führt bei Push auf Feature-Branches und in PRs nach `main` alle Tests auf Windows aus. Die Auslieferungsregeln verlangen vor dem Merge einen grünen Lauf.

## References

* `design.md#wer-prüft-was`
* `design.md#umsetzung`
* `design.md#key-decisions`
* `.github/workflows/windows.yml` (neu)
* `.claude/rules/delivery-workflow.md` (Abschnitt "Gates")
* `README.md` (Abschnitt "Entwicklung")
* `tests/test_browser.py` (wird ohne Chromium übersprungen)
* Feature-Dateien: keine, das Projekt hat keine `.feature`-Dateien

## Work

* [x] `windows.yml` nach `design.md#umsetzung` anlegen: Auslöser, `windows-latest`, Python 3.13, `uv sync --locked`, Chromium, `pytest -rs`
* [x] Nur `contents: read`, Zeitlimit, Actions auf Commit-SHA festlegen, älteren Lauf desselben Branches abbrechen
* [x] In `delivery-workflow.md` "Es gibt keine CI" ersetzen und die Regeln aus `design.md` ergänzen: Feature-Branch nach jedem Task-Merge pushen, grüner Lauf vor dem Merge (`gh run list`), Windows-Rechner bei Bedarf, Handtest nach Änderungen an `cameras/` oder OpenCV-Update
* [x] Windows-Lauf in `README.md` nennen
* [x] Stand auf den Feature-Branch `2026-12-30-windows-ci` mergen und pushen (`task/*` löst keinen Lauf aus)
* [x] Fehler aus dem ersten Lauf beheben
  **Note:** Erster Lauf ohne Fehler, nichts zu beheben.

## Verification

* [x] Der Lauf auf dem Feature-Branch ist grün, der Browsertest nicht übersprungen
  **Note:** Lauf 52809061091 auf 998932b: 288 passed, `test_browser.py` mit 4 Tests gelaufen, keine übersprungen.
* [x] Ein Push auf `task/*` startet keinen Lauf
  **Note:** Nach dem Push von `task/2026-12-30-windows-ci-02` zeigte `gh run list` nur den Lauf des Feature-Branches.
* [x] Die für geänderte Dateien unter `src/` oder `tests/` relevanten Tests laufen auch am Mac
  **Note:** Keine Dateien unter `src/` oder `tests/` geändert, daher keine Tests.
