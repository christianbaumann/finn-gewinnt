---
id: 04
dependencies:
- 03
---

# Task 04: Aufnahme live anzeigen

Bis zu 3 geworfene Darts erscheinen ohne Zutun live im Browser, mit Punkten, Summe und Kamerabildern.

## References

* `design.md#ablauf`
* `design.md#live-anzeige`
* `design.md#aufnahme-endet-beim-ziehen-der-darts`
* `../../../docs/brainstorm/live-anzeige.png`

## Work

* [x] `vision/scene.py`: ruhig, neuer Dart, Hand im Bild und Darts gezogen unterscheiden
* [x] Vergleichsbild nur in ruhiger Szene laufend aktualisieren, damit wechselndes Licht keine Treffer auslöst
* [x] `Turn` in `domain/turn.py` mit bis zu 3 Darts und Summe
* [x] Live-Seite in `web/` nach dem Entwurf: Scheibe, Trefferliste, 3 Kamerabilder mit Dartachse, Knopf für die nächste Aufnahme
  **Note:** Eigener Befehl `finn-gewinnt live`, da Kalibrierseite und Live-Anzeige die Kameras nicht gleichzeitig öffnen können. Knopf "Treffer korrigieren" folgt mit Task 05
* [x] Anzeige ohne Neuladen aktualisieren, Verbindungsabbruch sichtbar machen

## Verification

* [x] Eine gespeicherte Bildfolge mit 3 Darts und anschließendem Ziehen ergibt genau 3 Treffer, danach eine leere neue Aufnahme
  **Note:** `test_turn_gives_three_hits_then_pull` (alle 4 Aufnahmen, Felder richtig), `test_shows_turn_and_starts_next_after_pull`
* [x] Langsame Helligkeitsänderung und eine Hand vor der Scheibe erzeugen keinen Treffer
  **Note:** `test_slow_brightness_change_is_no_hit`, `test_hand_in_front_of_board_is_no_hit` (gezeichnete Hand, 11 % der Scheibe)
* [x] Bewegung außerhalb der Scheibe erzeugt keinen Treffer
  **Note:** `test_movement_outside_board_is_no_hit`
* [x] Treffer erscheint unter 1 s, nachdem der Dart steckt
  **Note:** Ad hoc in Echtzeit mit 30 fps abgespielt: 0,47 bis 0,86 s bis zum Treffer, dazu bis 0,1 s Abfrage im Browser. `test_hit_is_reported_quickly`
* [x] Von Hand: 5 echte Aufnahmen laufen ohne Eingriff am Rechner durch
  **Note:** Vom Nutzer am Gerät geworfen (2026-12-29): 7 Aufnahmen, Ziehen jedes Mal erkannt. 20 von 21 Darts erkannt, 1 "unklar"
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 177 Tests, `ruff check`, `ruff format --check`
