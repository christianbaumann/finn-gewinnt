# Übergabe

Phase: implement. Stand 2027-01-01. Pfade relativ zum Haupt-Checkout.

## Nächste Schritte

1. Task 02 prüfen und mergen
2. Task 01 fertigstellen, messen, mergen
3. Windows-Paket fertigstellen (unten), dann Zeitmessung durch den Nutzer
4. Entscheidung zu den Abbruchgrenzen. Reißt eine: Nutzer fragen, 03 bis 06 nicht beginnen

## Angehaltene Tasks

Released. Resume these first. To take one, delete its row, commit, push.

| task | branch | worktree | done so far | next step | CI run |
|---|---|---|---|---|---|
| 01 | `task/2027-01-01-3d-dart-second-opinion-01`, nicht gepusht | `.agents/worktrees/2027-01-01-3d-dart-second-opinion-01` | Umzug nach `vision/` committet (`a7db0ca`). `vision/dart_fit.py` geschrieben, uncommittet, ohne Tests | siehe [Task 01](#task-01) | keiner |
| 02 | `task/2027-01-01-3d-dart-second-opinion-02`, nicht gepusht | `.agents/worktrees/2027-01-01-3d-dart-second-opinion-02` | Fertig committet (`5609ecc`), 337 lokale Tests und Ruff grün. `evaluate` an `turns-check` vorher und nachher 69/70 | Rebase, /verify durch zweiten Agenten, push, Windows-Lauf mit `tests/test_browser.py` (neuer Test `test_dart_to_check_is_marked_until_corrected`, lief noch nie) | keiner |

## Task 01

Entwürfe in `.agents/worktrees/2027-01-01-3d-dart-second-opinion-entwuerfe/task01/` (kein Worktree, nicht in Git).

1. `test_dart_fit_draft.py` (lief noch nie) nach `tests/test_dart_fit.py`, mit `dart_fit.py` committen
2. `data/synth/dartfit-1/varianten-schwierig.tmp` (732 MB, abgebrochener Lauf von uns) löschen. Dann aus dem Worktree für Startwert 1 und 3, je `schwierig` 120 und `wie-echt` 40:
   `uv run --group synth python -m tools.synth.generate varianten <Teil> --count <n> --seed <s> --data <Haupt-Checkout>/data --out <Haupt-Checkout>/data/synth/dartfit-<s>/varianten-<Teil>`
3. `eval.py <aus.jsonl> clean,after1,all1 axesgrid,free,axes <Ordner>` über `data/turns`, `turns-check`, `turns-check2` und beide Sätze, dann `an.py`
4. `MIN_SCORE = 0.30` ist ein Platzhalter: nur an Startwert 1 einstellen, an Startwert 3 und echten Würfen prüfen. Der Kommentar dort verweist auf einen Abschnitt in `genauigkeit.md`, den es noch nicht gibt
5. `tools/measure_time.py <Ordner> [<Ordner> ...]` bauen, das Windows-Skript ruft genau das auf: Median und langsamster Dart aus Regeln, 3D-Dart und 0,3 s Ruhe, ein Prozess, absolute Pfade, Umlaute auf cp1252-Konsole, Exit ungleich 0 bei Fehler
6. `CLAUDE.md` (Aufbau), `docs/bedienung.md`

Teilmessungen mit `GENERIC_SHAPE`, ohne Schwelle, noch nichts eingestellt. Keine Abbruchgrenze ist vollständig gemessen:

| Messung | Ergebnis |
|---|---|
| 7 `real-*`, Achsen und Raster | 6 richtig, keiner im damaligen falschen Feld |
| 7 `real-*`, freie Suche | 5 richtig |
| 12 Würfe aus `data/turns` | 12 einig und richtig |
| Langsamster Dart samt Ruhe, Mac | etwa 0,9 s, die Windows-Grenze von 1 s ist damit gefährdet |

## Windows-Paket

Vom Nutzer gewünscht: Anleitung, mit der eine Claude-Sitzung am Windows-Rechner durch Zeitmessung (Task 01, 03) und Abnahme (Task 06) führt, möglichst viel automatisch.

- Entwurf in `.agents/worktrees/2027-01-01-3d-dart-second-opinion-entwuerfe/windows/`: `anleitung.md`, `helfer.py`, `test_helfer.py`. Ziel: `windows/` in diesem Änderungsordner, auf `main`
- Geprüft: Ruff und 13 Tests am Mac. Nie gelaufen: die Befehle im Ganzen, irgendetwas unter Windows. Anleitung noch nicht gegengelesen
- Weiter: in einem temporären Klon mit Platzhalter für `measure_time.py` `faellig`, `vorbereiten`, `zeit`, `stand`, `auswerten` durchspielen, `meta.json` dabei mit Zusatzschlüsseln `shape` und `check`. `werfen` und `kalibrieren` öffnen Kameras, am Mac nicht starten. Ergebnisdateien auf Nutzernamen und Pfade prüfen
- Danach auf `main` ablegen und `test_helfer.py` über `windows.yml` mit `--ref main` laufen lassen
- Der alte Stand (`319aa27`) ignoriert unbekannte Schlüssel in `meta.json`, nur gelesen, nicht ausgeführt
- `data/turns*` fehlt am Windows-Rechner vermutlich (Aufnahmen tragen Kamera-IDs vom Mac). Dann misst das Skript an `tests/fixtures`

## Offene Fragen an den Nutzer

- Zahl der erträglichen unnötigen Hinweise, spätestens vor Task 06 (`design.md#offen`)
- Liegen `data/turns*` am Windows-Rechner? Sonst kopieren oder an den Fixtures messen

## Festgelegt

- Subagenten: Claude Sonnet. Trefferquoten an `data/` nur am Mac messbar, weil nicht in Git; Browsertests nur in GitHub Actions. Dem Nutzer so mitgeteilt, kein Einwand
