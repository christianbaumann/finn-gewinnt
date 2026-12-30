---
id: 20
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

* [ ] `generate.py`: Satz, Teil, Anzahl, Startwert und Zielordner als Argumente, speichert über `save_turn`, ergänzt `synth`
* [ ] `spec` um `traits(spec)` aus `variants.py` ergänzen, sonst fehlen die benannten Eigenschaften in der Auswertung; Varianten je Problemfall mit eigenem Aufruf ziehen, damit jeder Wert in jedem Fall gleich oft vorkommt
* [ ] Leere Scheiben aus den vorhandenen Aufnahmen wählen. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [ ] Beide Sätze erst nach Task 22 erzeugen: je 120 schwierige und 40 wie echt verteilte Aufnahmen
* [ ] Mit `report.py` auswerten, Fehlerbilder ansehen, Ursachen ordnen
* [ ] Mit dem Nutzer Ziele je Problemfall festlegen und Task 21 bei Bedarf je Ursache aufteilen
* [ ] Befehle und Ergebnis dokumentieren

## Verification

* [ ] `evaluate` liest die erzeugten Aufnahmen ohne Änderung
* [ ] Gleicher Startwert ergibt gleiche Einstiche, Darts und Bilder
* [ ] Bestätigtes Feld und Punkt entsprechen dem geplanten Einstich
* [ ] Quoten je Satz, Teil, Problemfall und Darteigenschaft stehen in `docs/genauigkeit.md`
* [ ] Ziele je Problemfall stehen im Design
* [ ] Alle Tests und der Linter laufen fehlerfrei
