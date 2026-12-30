---
id: 01
status: done
dependencies: []
---

# Task 01: 501-Regeln berechnen

**Ergebnis:** Aus Spielern und Aufnahmen folgt jederzeit der Spielstand: Rest, wer wirft, Überworfen, Legs, Anwurf und Sieger, für 1 bis 4 Spieler.

## References

* `design.md#regeln`
* `design.md#leg-ende`
* `design.md#kern`
* `design.md#spielstand-aus-den-aufnahmen-berechnen`
* Neu: `src/finn_gewinnt/domain/game.py`, `tests/test_game.py`
* Nur lesen: `domain/turn.py` (`Dart`, `Dart.score`), `domain/board.py` (`Score.label`)
* Feature-Dateien: keine

## Work

* [x] `Game` als unveränderliche Datenklasse mit `finish_turn`, `undo` und `standing(current)`
* [x] `Standing`: Leg, wer wirft, je Spieler Rest, Legs, Darts, Average (Leg und Spiel), letzte Aufnahme, dazu überworfen, Finish, Leg- und Spielsieger, Reihenfolge der Finishes
* [x] Je Aufnahme abrufbar machen, welche Darts zählen und wie hoch der Rest vor jedem war. Statistik und Ansagen bauen darauf auf
* [x] Ungültige Einstellungen mit eigenen Fehlertypen ablehnen: 0 oder mehr als 4 Spieler, leere oder doppelte Namen, Gewinn-Legs unter 1, "bis alle fertig sind" mit mehr als 1 Leg oder unter 3 Spielern
* [x] Tests zuerst, je Zeile der Regeltabelle einer

## Verification

* [x] Rest 32: D16 beendet das Leg, 16 und 16 überwirft, T10 und 1 überwirft (Rest 1). Überworfen lässt den Rest bei 32 und zählt 3 Darts
* [x] Darts nach Finish oder Überworfen ändern nichts. Bull zählt als Double
* [x] Eine Aufnahme mit 0, 1 oder 2 Darts zählt 3 Darts, ein Finish nur die geworfenen
* [x] Bei 4 Spielern beginnt Leg 2 mit Spieler 2, Leg 5 wieder mit Spieler 1
* [x] "bis alle fertig sind": Fertige werden übersprungen, Ende bei einem Übrigen
* [x] Ein Spieler allein kann ein Spiel beenden
* [x] `undo` nach einem Leg- oder Spielende stellt den Stand davor her und liefert die Darts der Aufnahme
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_game.py` (40 Tests) und Zweitprüfung. Commits `a301595`, `343d66b`. API: `Game.finish_turn/undo/standing`; `leg_winner` und `finishes` sind nach Wertung eines nicht letzten Legs leer (`turns[-1]` nutzen).
