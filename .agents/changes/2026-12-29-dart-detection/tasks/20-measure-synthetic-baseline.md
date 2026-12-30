---
id: 20
status: in-progress
dependencies:
- 16
- 17
- 18
- 19
---

# Task 20: Testsätze erzeugen und Ausgangsquote messen

Für Referenzdart und Varianten steht fest, wie gut die Erkennung heute ist und woran sie scheitert.

## References

* `synthetic-throws.md#würfe`
* `synthetic-throws.md#schnittstellen`
* `synthetic-throws.md#drei-viertel-schwierige-würfe`
* Neu: `tools/synth/generate.py`, `tests/test_synth_generate.py`
* `src/finn_gewinnt/storage.py`: `save_turn` (nur lesen)
* `docs/genauigkeit.md`, `docs/bedienung.md`, `CLAUDE.md`
* `synthetic-throws.md`: Ziele je Problemfall
* Feature-Dateien: keine

## Work

* [x] `generate.py`: Satz, Teil, Anzahl, Startwert und Zielordner als Argumente, speichert über `save_turn`, ergänzt `synth`
* [x] `spec` um `traits(spec)` aus `variants.py` ergänzen, sonst fehlen die benannten Eigenschaften in der Auswertung; Varianten je Problemfall mit eigenem Aufruf ziehen, damit jeder Wert in jedem Fall gleich oft vorkommt
* [x] Leere Scheiben aus den vorhandenen Aufnahmen wählen. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [x] Beide Sätze erst nach Task 22 erzeugen: je 120 schwierige und 40 wie echt verteilte Aufnahmen
* [x] Mit `report.py` auswerten, Fehlerbilder ansehen, Ursachen ordnen
* [-] Mit dem Nutzer Ziele je Problemfall festlegen und Task 21 bei Bedarf je Ursache aufteilen
* [x] Befehle und Ergebnis dokumentieren

## Verification

* [x] `evaluate` liest die erzeugten Aufnahmen ohne Änderung
  **Note:** Alle 8 Sätze ausgewertet, unabhängig wiederholt mit gleichem Ergebnis
* [x] Gleicher Startwert ergibt gleiche Einstiche, Darts und Bilder
  **Note:** Verified via `tests/test_synth_generate.py`, dazu 8 Aufnahmen neu gerendert, bytegleich
* [x] Bestätigtes Feld und Punkt entsprechen dem geplanten Einstich
  **Note:** Alle 1920 Darts neu geplant und verglichen
* [x] Quoten je Satz, Teil, Problemfall und Darteigenschaft stehen in `docs/genauigkeit.md`
  **Note:** Mit eigenem Skript unabhängig nachgerechnet
* [-] Ziele je Problemfall stehen im Design
  **Note:** Bis auf "eng", siehe `synthetic-throws.md#ziele-je-problemfall`
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Code, Doku und Sätze sind fertig und in `2026-12-29-dart-detection` gemergt. Task 21 ist in Tasks 23 bis 26 aufgeteilt. Offen: Ziel für "eng".
* Abweichungen vom Design: 0,5 mm Mindestabstand zur Drahtmitte für alle Darts, Kontrollsatz mit Startwert 2, `makes_case` je Dart in `synth`, je Startwert 9,6 GB.
