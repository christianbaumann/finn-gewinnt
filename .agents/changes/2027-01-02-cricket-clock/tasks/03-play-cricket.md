---
id: 03
dependencies:
- 01
status: done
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

* [x] Regeln je Zeile der Tabelle im Design, Ziele je Spiel
* [x] Random Cricket: Ziele beim Start ziehen und als Option speichern, Revanche zieht neu
* [x] Spielstand mit Marks, Punkten, MPR und Legs
* [x] Ergebnis: Rangliste, MPR, beste Aufnahme in Marks, Punkte, über alle Legs
* [x] Ansagen: Marks nach dem 3. Dart, bei Sieg "Game Shot" (beim letzten Leg mit "Match")

## Verification

* [x] T20 bei 2 Marks auf der 20 schließt mit 1 Mark und gibt 40 Punkte (Standard)
  **Note:** `tests/test_cricket.py` (D20, dann T20)
* [x] Cut Throat gibt die Punkte jedem, der das Ziel offen hat, No Score niemandem
  **Note:** `tests/test_cricket.py`
* [x] Ein totes Ziel zählt weder für Punkte noch für MPR
  **Note:** `tests/test_cricket.py`
* [x] Alle Ziele zu, aber weniger Punkte: kein Sieg (Standard)
  **Note:** `tests/test_cricket.py`
* [x] In Cut Throat gewinnt am Ende der Aufnahme auch ein Spieler, der nicht Werfer ist
  **Note:** `tests/test_cricket.py`
* [x] Nach Neustart und Rückgängig sind Stand und Random-Ziele dieselben
  **Note:** `tests/test_cricket_session.py`
* [x] Browser: ein Spiel zu zweit mit Korrektur, Rückgängig und Ergebnis
  **Note:** `tests/test_cricket_browser.py`, Windows-Lauf 53286114064
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** Windows-Lauf 53286114064; `ruff check src tests tools`, ohne Pfade meldet es Fehler in alten Prototypen unter `.agents/changes/`

## Notizen

* MPR = schließende oder punktende Marks / Darts x 3, über alle Legs; im Siegwurf zählen nur die eingegebenen Darts
* Marks-Ansage nur nach einem 3. Dart
