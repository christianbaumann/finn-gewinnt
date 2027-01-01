# Übergabe

Phase: implement. Stand 2027-01-01. Pfade relativ zum Haupt-Checkout.

## Nächste Schritte

1. Windows-Paket fertigstellen (unten), dann Zeitmessung durch den Nutzer
2. Entscheidung zur Zeitgrenze. Reißt sie: Nutzer fragen, 03 bis 06 nicht beginnen

Messwerte aus Task 01: `docs/genauigkeit.md` im Feature-Branch.

## Windows-Paket

Vom Nutzer gewünscht: Anleitung, mit der eine Claude-Sitzung am Windows-Rechner durch Zeitmessung (Task 01, 03) und Abnahme (Task 06) führt, möglichst viel automatisch.

- Entwurf in `.agents/worktrees/2027-01-01-3d-dart-second-opinion-entwuerfe/windows/`: `anleitung.md`, `helfer.py`, `test_helfer.py`. Ziel: `windows/` in diesem Änderungsordner, auf `main`
- Geprüft: Ruff und 13 Tests am Mac. Nie gelaufen: die Befehle im Ganzen, irgendetwas unter Windows. Anleitung noch nicht gegengelesen
- Weiter: in einem temporären Klon mit Platzhalter für `measure_time.py` `faellig`, `vorbereiten`, `zeit`, `stand`, `auswerten` durchspielen, `meta.json` dabei mit Zusatzschlüsseln `shape` und `check`. `werfen` und `kalibrieren` öffnen Kameras, am Mac nicht starten. Ergebnisdateien auf Nutzernamen und Pfade prüfen
- Danach auf `main` ablegen und `test_helfer.py` über `windows.yml` mit `--ref main` laufen lassen
- Der alte Stand (`319aa27`) ignoriert unbekannte Schlüssel in `meta.json`, nur gelesen, nicht ausgeführt
- `data/turns*` fehlt am Windows-Rechner vermutlich (Aufnahmen tragen Kamera-IDs vom Mac). Dann misst das Skript an `tests/fixtures`

## Offene Fragen an den Nutzer

- Liegen `data/turns*` am Windows-Rechner? Wird dort zu Beginn der Messung geprüft, sonst kopieren oder an den Fixtures messen

## Festgelegt

- Task 03 bis 06 erst nach der Zeitmessung am Windows-Rechner
- Ein gemeinsames Windows-Paket mit `2027-01-01-faster-detection`, zwei Termine: erst Zeitmessungen und Bildserien, später die 100 Würfe
- Subagenten: Claude Sonnet. Trefferquoten an `data/` nur am Mac messbar, weil nicht in Git; Browsertests nur in GitHub Actions. Dem Nutzer so mitgeteilt, kein Einwand
