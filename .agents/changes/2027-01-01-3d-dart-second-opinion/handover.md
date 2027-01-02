# Übergabe

Phase: implement. Stand 2027-01-02. Gilt auch für [`2027-01-01-faster-detection`](../2027-01-01-faster-detection/design.md). Keine angehaltenen Tasks, keine uncommitteten Änderungen, keine offenen CI-Läufe.

## Nächste Schritte

1. Nutzer: Termin 1 am Windows-Rechner ([`windows/anleitung.md`](windows/anleitung.md)). Ergebnisse kommen als `windows/ergebnis-*` auf `main`
2. `faster-detection` Task 05 abschließen: Windows-Werte in `docs/genauigkeit.md`, PR 1 nach `main`. Den PR mergt der Nutzer
3. Task 01 hier entscheiden. Zeitgrenze gerissen: Nutzer fragen. Gehalten: `main` mit PR 1 in den 3D-Branch mergen, dann Task 03 und 04
4. `faster-detection` Task 08 auf Branch `2027-01-01-faster-detection-quiet`: `QUIET_S` nach der Auswertung der Serien, dann PR 2
5. Nach Task 05 hier: Termin 2

Blockiert bis Termin 1: Task 01 (Zeit am Windows-Rechner), in `faster-detection` Task 05 und 08. Task 03 bis 06 hier hängen an Task 01.

## Neue falsch erkannte Würfe

Commit `0ea8be3` vom Windows-Rechner, 2027-01-01, noch nicht ausgewertet: 45 Aufnahmen `data/turns/20270101-*`, darin 37 falsch oder nicht erkannte Darts mit Bildern (25 falsches Feld, 12 kein Treffer) und 32 von Hand ergänzte ohne Bild.

- Nur die Fehler wurden committet: Aus diesen Aufnahmen folgt keine Trefferquote. Gesamtzahl der Würfe und Codestand beim Werfen sind unbekannt, den Nutzer fragen
- `data/turns` am Mac enthält sie jetzt auch. Die Grenzen "190/191" und "347 echte Würfe" meinen nur `data/turns/20261229-*`, `turns-check` und `turns-check2`
- `time_detection`, `measure_time` und `windows/helfer.py` nehmen den ganzen Ordner. Bei `vergleich` zählt alt gegen neu, das bleibt gültig
- Vorschlag: 3D-Dart an diesen 37 Darts prüfen, sie dienten nie zum Einstellen

## Beim Weiterarbeiten beachten

- 3D-Branch und PR 1 haben Konflikte in `CLAUDE.md`, `docs/bedienung.md`, `tests/test_browser.py`, keine im Code
- `tools/measure_time.py` zählt den 3D-Dart nach Task 03 doppelt: dort anpassen, der Helfer rechnet es bis dahin heraus
- `fit_dart` braucht die leere Scheibe und erkennt "nur ein steckender Dart bewegt" nicht selbst
- Pi (gpt-6.1-sol) war nicht erreichbar, `aikeys.maibornwolff.de` nicht auflösbar. Nutzer: nur Sonnet
- `.agents/worktrees/2027-01-01-3d-dart-second-opinion-entwuerfe` ist überholt, kann weg
- `no-score` (Branch und Worktree) gehört einer anderen Sitzung

## Antworten des Nutzers

- Prüfhinweise: keine Grenze vorab, nach den 100 Würfen entscheiden
- Einbau des 3D-Darts erst nach der Zeitmessung am Windows-Rechner
- Ob `data/turns*` vom Mac am Windows-Rechner liegt, prüft die Anleitung
- Trefferquoten nur am Mac (`data/`), UI-Tests nur in GitHub Actions

## Offene Frage an den Nutzer

- `0ea8be3` legt rund 300 Bilder in das öffentliche Repo, obwohl `data/` in `.gitignore` steht. Gewollt?
