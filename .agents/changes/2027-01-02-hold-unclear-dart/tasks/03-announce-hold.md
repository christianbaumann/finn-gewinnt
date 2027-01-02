---
id: 03
dependencies:
- 01
- 02
---

# Task 03: Sperre ansagen, Summe zurückhalten

**Ergebnis:** Ein unklarer Dart wird beim Erkennen und beim Ziehen angesagt. Die Summe kommt erst, wenn alles geklärt ist.

## References

* `design.md#meldungen`, `design.md#umsetzung`, `design.md#summen-ansage-erst-nach-der-klärung`
* `src/finn_gewinnt/web/calls.py` (`announce`), `web/session.py` (`_announcing`)
* neu `tests/test_hold_calls.py`
* `docs/bedienung.md` (Ansagen)
* Feature-Dateien: keine

## Work

* [ ] Ansage `check-dart` beim Erkennen eines sperrenden Darts und beim Ziehen, auch ohne laufendes Spiel
* [ ] Eine noch wartende Ansage entfällt, sobald der Dart geklärt ist
* [ ] Während der Sperre weder Summe noch "No score!"
* [ ] Klärt eine Änderung eine gezogene Aufnahme: Summe oder "Game Shot" **und** Rest des Nächsten ansagen (`announce` liefert beim Wechsel heute nur den Rest)

## Verification

* [ ] Unklarer dritter Dart: nur "Please check your dart", keine Summe
* [ ] Ziehen während der Sperre wiederholt die Ansage
* [ ] Korrektur vor dem Ziehen sagt die richtige Summe
* [ ] Korrektur nach dem Ziehen sagt Summe, dann "You require", falls zutreffend
* [ ] Korrektur, die das Leg beendet, sagt "Game Shot"
* [ ] Ansagen ohne unklaren Dart sind unverändert
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
