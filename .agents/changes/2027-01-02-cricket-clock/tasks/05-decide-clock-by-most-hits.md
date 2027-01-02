---
id: 05
dependencies:
- 04
status: done
---

# Task 05: "1 Dart", "3 Darts" und Stechen

**Ergebnis:** Around the Clock bietet die Modi "1 Dart" und "3 Darts", in denen die meisten Treffer gewinnen, bei Gleichstand nach einem Stechen.

## References

* `design.md#wann-das-ziel-weiterrückt`, `design.md#abweichungen-von-der-referenz-app`, `design.md#schnittstelle`, `design.md#speicher`
* `domain/around_the_clock.py`, `web/games/around_the_clock.py`, `web/static/games/around_the_clock.js`
* `web/session.py`, `web/live_app.py` (`POST /api/game/tiebreak`)
* `tests/test_around_the_clock*.py`, `docs/bedienung.md`
* Feature-Dateien: keine

## Work

* [x] Beide Modi: alle spielen alle Ziele, meiste Treffer gewinnen das Leg
* [x] Gleichstand: Das Spiel wartet auf die Wahl unter den Gleichen, Würfe dabei zählen nicht
* [x] Wahl je Leg als Option speichern, "Rückgängig" nimmt zuerst sie zurück
* [x] "Game Shot" mit dem Ziehen oder mit der Wahl

## Verification

* [x] Bei "1 Dart" gewinnt nicht der Startspieler, sondern wer mehr Treffer hat
  **Note:** `tests/test_around_the_clock.py`
* [x] Bei Gleichstand beginnt das nächste Leg erst nach der Wahl; ein nicht beteiligter Spieler wird abgelehnt
  **Note:** `tests/test_around_the_clock.py`, `tests/test_around_the_clock_session.py`
* [x] Neustart während des Stechens fragt wieder nach
  **Note:** `tests/test_around_the_clock_session.py`
* [x] Browser: Gleichstand, Wahl, Rückgängig
  **Note:** `tests/test_around_the_clock_browser.py`, Windows-Lauf 53288374892
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** Windows-Lauf 53288374892; `ruff check src tests tools`, ohne Pfade meldet es Fehler in alten Prototypen unter `.agents/changes/`

## Notizen

* Wahl steht als `tiebreaks` (Liste aus Zahl der Aufnahmen und Name) in den Optionen; gemeinsame Basis: `Match.choose_winner`, `Standing.tie`
* Während des Stechens ist "Rückgängig" gesperrt, solange erkannte Darts in der Aufnahme stehen
