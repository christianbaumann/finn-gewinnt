# Übergabe

Stand 2027-01-02. Gilt auch für [`2027-01-01-faster-detection`](../2027-01-01-faster-detection/design.md). Keine angehaltenen Tasks.

## Nächste Schritte

1. Ohne Warten möglich: Task 07 und 08 hier, dazu [Erkennung in eigenem Thread](../2027-01-02-recognition-thread/design.md) und [steckende Darts und Randdarts](../2027-01-02-stuck-and-edge-darts/design.md)
2. Nutzer: Termin 1 am Windows-Rechner ([`windows/anleitung.md`](windows/anleitung.md)), am besten nach Task 08, mit Netzteil. Ergebnisse kommen als `windows/ergebnis-*` auf `main`
3. `faster-detection` Task 05 abschließen: Windows-Werte in `docs/genauigkeit.md`, PR 1 nach `main`. Den PR mergt der Nutzer
4. Task 01 hier entscheiden. Zeitgrenze gerissen: Nutzer fragen. Gehalten: `main` mit PR 1 in den 3D-Branch mergen, dann Task 03 und 04
5. `faster-detection` Task 08 auf Branch `2027-01-01-faster-detection-quiet`: `QUIET_S` nach der Auswertung der Serien, dann PR 2

Blockiert bis Termin 1: Task 01, damit 03 und 04, in `faster-detection` Task 05 und 08.

## Würfe vom 2027-01-01

Ausgewertet in [`design.md`](design.md#würfe-vom-2027-01-01). Geworfen mit der installierten v0.1.0, nicht mit dem Repo-Stand.

- `data/turns` enthält sie jetzt auch. Die Grenzen "190/191" und "347 echte Würfe" meinen nur `data/turns/20261229-*`, `turns-check` und `turns-check2`
- `time_detection`, `measure_time` und `windows/helfer.py` nehmen den ganzen Ordner. Bei `vergleich` zählt alt gegen neu, das bleibt gültig

## Beim Weiterarbeiten beachten

- 3D-Branch und PR 1 haben Konflikte in `CLAUDE.md`, `docs/bedienung.md`, `tests/test_browser.py`, keine im Code
- `fit_dart` braucht die leere Scheibe und erkennt "nur ein steckender Dart bewegt" nicht selbst
- `session.py` ändern auch `cricket-clock`, `camera-reconnect` und `hold-unclear-dart`
- `.agents/worktrees/2027-01-01-3d-dart-second-opinion-entwuerfe` ist überholt, kann weg

## Antworten des Nutzers

- Prüfhinweise: keine Grenze vorab, nach den 100 Würfen entscheiden
- Einbau des 3D-Darts erst nach der Zeitmessung am Windows-Rechner
- Ob `data/turns*` vom Mac am Windows-Rechner liegt, prüft die Anleitung
- Trefferquoten nur am Mac (`data/`), UI-Tests nur in GitHub Actions
- Agenten: nur Sonnet
- Bilder der Aufnahmen: nach der Auswahl der Testfälle aus `main` nehmen (Task 10)
