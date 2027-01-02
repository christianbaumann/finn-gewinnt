---
id: 03
dependencies:
- 01
---

# Task 03: Cricket spielen

**Ergebnis:** Cricket, Tac Tics und Random Cricket sind mit Standard, Cut Throat und No Score vollständig spielbar, mit Spielstand, Rückgängig, Neustart, Ergebnis, Revanche und Ansagen.

## References

* `design.md#cricket`, `design.md#oberfläche`, `design.md#ansagen`, `design.md#abweichungen-von-der-referenz-app`
* Neu: `domain/cricket.py`, `web/games/cricket.py`, `web/static/games/cricket.js`
* Je eine Zeile in `domain/games.py` und `live.html`
* Neu: `tests/test_cricket.py`, `tests/test_cricket_session.py`, `tests/test_cricket_browser.py`
* `docs/bedienung.md` (Abschnitt Cricket)
* Feature-Dateien: keine

## Work

* [ ] Regeln je Zeile der Tabelle im Design, Ziele je Spiel
* [ ] Random Cricket: Ziele beim Start ziehen und als Option speichern, Revanche zieht neu
* [ ] Spielstand mit Marks, Punkten, MPR und Legs
* [ ] Ergebnis: Rangliste, MPR, beste Aufnahme in Marks, Punkte, über alle Legs
* [ ] Ansagen: Marks nach dem 3. Dart, bei Sieg "Game Shot" (beim letzten Leg mit "Match")

## Verification

* [ ] T20 bei 2 Marks auf der 20 schließt mit 1 Mark und gibt 40 Punkte (Standard)
* [ ] Cut Throat gibt die Punkte jedem, der das Ziel offen hat, No Score niemandem
* [ ] Ein totes Ziel zählt weder für Punkte noch für MPR
* [ ] Alle Ziele zu, aber weniger Punkte: kein Sieg (Standard)
* [ ] In Cut Throat gewinnt am Ende der Aufnahme auch ein Spieler, der nicht Werfer ist
* [ ] Nach Neustart und Rückgängig sind Stand und Random-Ziele dieselben
* [ ] Browser: ein Spiel zu zweit mit Korrektur, Rückgängig und Ergebnis
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
