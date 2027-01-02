---
id: 05
dependencies:
- 04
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

* [ ] Beide Modi: alle spielen alle Ziele, meiste Treffer gewinnen das Leg
* [ ] Gleichstand: Das Spiel wartet auf die Wahl unter den Gleichen, Würfe dabei zählen nicht
* [ ] Wahl je Leg als Option speichern, "Rückgängig" nimmt zuerst sie zurück
* [ ] "Game Shot" mit dem Ziehen oder mit der Wahl

## Verification

* [ ] Bei "1 Dart" gewinnt nicht der Startspieler, sondern wer mehr Treffer hat
* [ ] Bei Gleichstand beginnt das nächste Leg erst nach der Wahl; ein nicht beteiligter Spieler wird abgelehnt
* [ ] Neustart während des Stechens fragt wieder nach
* [ ] Browser: Gleichstand, Wahl, Rückgängig
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
