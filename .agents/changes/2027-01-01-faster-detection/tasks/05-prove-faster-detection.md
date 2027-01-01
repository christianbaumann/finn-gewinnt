---
id: 05
status: blocked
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

* [x] Worktree mit dem Stand von `main` vor PR 1 anlegen
* [x] Mac: gesamter Vergleich, dazu einzeln nach 01, 02 und 03, mit `--turns` über alle 347 Darts
* [x] Windows-Rechner: Der Nutzer führt denselben Vergleich mit `tests/fixtures` aus, Befehle fertig zum Kopieren mitgeben
* [x] Tabelle und Bedingungen (Rechner, Last) in `genauigkeit.md` und in die PR-Beschreibung
* [x] Grenze verfehlt: am Windows-Rechner profilieren, Ergebnis dem Nutzer zur Entscheidung vorlegen

## Verification

* [ ] Jede Zeile aus `design.md#abnahme-pr-1` mit Messwert belegt (manual testing required)
  * **Note:** Mac gemessen (`docs/genauigkeit.md`, "Schnellere Anzeige"): `Scene.update` 32,4 auf 4,7 ms, `recognize` 158,3 auf 42,7 ms, 347 Darts gleich. Es fehlen alle Windows-Werte und die Zeit bis zur Anzeige
* [x] 347 von 347 Darts gleich
  * **Note:** am Mac, dazu 3 Bildpaare ohne bestätigtes Feld und 32 Fixtures, zusammen 382 ohne Abweichung
* [x] Gemessene Werte ersetzen keine Schätzung stillschweigend: Abweichungen vom Design sind genannt
  * **Note:** in `docs/genauigkeit.md` genannt
* [ ] Windows-Lauf der ganzen Suite vor dem Merge grün (manual testing required)
  * **Note:** läuft mit dem PR

## Blockiert

Mac-Teil in den Feature-Branch gemergt. Es fehlt Termin 1 am Windows-Rechner: [Anleitung](../../2027-01-01-3d-dart-second-opinion/windows/anleitung.md). Danach Werte in `docs/genauigkeit.md` eintragen, PR nach `main`.

Abweichung: Die Zeit bis zur Anzeige wird nur am Windows-Rechner gemessen, am Mac laufen nach Vorgabe des Nutzers keine UI-Tests. Dort ist sie gerechnet: 508 auf 358 ms.
