# Übergabe

Phase: implement. Stand 2027-01-01. Pfade relativ zum Haupt-Checkout.

## Nächste Schritte

1. Termin 1 am Windows-Rechner durch den Nutzer ([Windows-Paket](#windows-paket))
2. Entscheidung zur Zeitgrenze. Reißt sie: Nutzer fragen, 03 bis 06 nicht beginnen

Messwerte aus Task 01: `docs/genauigkeit.md` im Feature-Branch.

## Windows-Paket

[`windows/anleitung.md`](windows/anleitung.md), gemeinsam für beide Änderungen. Der Nutzer startet damit eine Claude-Sitzung am Windows-Rechner.

- Termin 1: Zeitvergleich für PR 1, Zeit des 3D-Darts, etwa 40 Bildserien. Entscheidet über Task 01 hier und Task 05 und 08 in `2027-01-01-faster-detection`
- Termin 2, nach Task 03 bis 05: 100 Abnahmewürfe, kurzes Spiel. Vorher muss `main` mit PR 1 im 3D-Branch sein
- Am Mac ohne Kameras und Browser durchgespielt
- Nach Task 03 misst `tools/measure_time.py` den 3D-Dart doppelt: dort anpassen, der Helfer rechnet es bis dahin heraus

## Offene Fragen an den Nutzer

- Liegen `data/turns*` am Windows-Rechner? Wird dort zu Beginn der Messung geprüft, sonst kopieren oder an den Fixtures messen

## Festgelegt

- Task 03 bis 06 erst nach der Zeitmessung am Windows-Rechner
- Ein gemeinsames Windows-Paket mit `2027-01-01-faster-detection`, zwei Termine: erst Zeitmessungen und Bildserien, später die 100 Würfe
- Subagenten: Claude Sonnet. Trefferquoten an `data/` nur am Mac messbar, weil nicht in Git; Browsertests nur in GitHub Actions. Dem Nutzer so mitgeteilt, kein Einwand
