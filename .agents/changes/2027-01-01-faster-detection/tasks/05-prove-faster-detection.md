---
id: 05
status: open
dependencies:
- 01
- 02
- 03
- 04
---

# Task 05: Gewinn von PR 1 belegen

**Ergebnis:** Vorher und nachher sind auf Mac und Windows-Rechner gemessen, die Abnahme von PR 1 ist entschieden.

## References

* PR 1, Feature-Branch `2027-01-01-faster-detection`
* `design.md#abnahme-pr-1`
* `design.md#vorhernachher`
* `docs/genauigkeit.md`: neuer Abschnitt am Ende
* Werkzeug: `tools/time_detection.py`
* Daten: `data/turns*` im Haupt-Checkout
* Feature-Dateien: keine

## Work

* [ ] Worktree mit dem Stand von `main` vor PR 1 anlegen
* [ ] Mac: gesamter Vergleich, dazu einzeln nach 01, 02 und 03, mit `--turns` über alle 347 Darts
* [ ] Windows-Rechner: Der Nutzer führt denselben Vergleich mit `tests/fixtures` aus, Befehle fertig zum Kopieren mitgeben
* [ ] Tabelle und Bedingungen (Rechner, Last) in `genauigkeit.md` und in die PR-Beschreibung
* [ ] Grenze verfehlt: am Windows-Rechner profilieren, Ergebnis dem Nutzer zur Entscheidung vorlegen

## Verification

* [ ] Jede Zeile aus `design.md#abnahme-pr-1` mit Messwert belegt
* [ ] 347 von 347 Darts gleich
* [ ] Gemessene Werte ersetzen keine Schätzung stillschweigend: Abweichungen vom Design sind genannt
* [ ] Windows-Lauf der ganzen Suite vor dem Merge grün
