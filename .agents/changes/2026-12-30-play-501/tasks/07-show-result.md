---
id: 07
status: todo
dependencies:
- 04
---

# Task 07: Ergebnis und Statistik zeigen

**Ergebnis:** Nach dem Spiel erscheinen Rangliste und Statistik je Spieler, eine Revanche startet mit einem Klick.

## References

* `design.md#statistik`
* `design.md#leg-ende`
* Neu: `src/finn_gewinnt/domain/statistics.py`, `web/static/result.js`, `tests/test_statistics.py`
* `src/finn_gewinnt/web/session.py`, `web/live_app.py`, `web/static/live.html`
* Feature-Dateien: keine

## Work

* [ ] Werte laut Design aus `Game` berechnen, Tests zuerst
* [ ] Rangliste nach Legs und Rest, bei "bis alle fertig sind" nach Reihenfolge der Finishes
* [ ] Ergebnis im Zustand, sobald das Spiel zu Ende ist. Allein entfällt die Rangliste
* [ ] "Revanche" startet mit denselben Spielern und Einstellungen, "Neues Spiel" führt zum Spielstart

## Verification

* [ ] Beispielspiel mit von Hand gerechneten Werten: Average, höchste Aufnahme, 100+, 140+, 180, höchstes Finish und Doppelquote stimmen
* [ ] Doppelquote: Darts bei Rest 50 und geradem Rest bis 40 zählen, auch beim Überwerfen. Ohne solchen Dart steht ein Strich statt 0 %
* [ ] Eine Aufnahme mit 180 zählt nicht zusätzlich als 100+ oder 140+
* [ ] Browsertest: Ergebnis erscheint nach dem letzten Finish, Revanche beginnt bei 501
* [ ] Alle Tests und der Linter laufen fehlerfrei
