---
id: 04
dependencies:
- 01
status: done
---

# Task 04: Around the Clock spielen (wer zuerst alle hat)

**Ergebnis:** Around the Clock ist in den Modi "bis getroffen" und "3 Darts bis 1, 2 oder 3 Treffer" mit allen Feldern, Reihenfolgen und Bull-Optionen vollständig spielbar.

## References

* `design.md#around-the-clock`, `design.md#oberfläche`, `design.md#ansagen`
* Neu: `domain/around_the_clock.py`, `web/games/around_the_clock.py`, `web/static/games/around_the_clock.js`
* `domain/board.py` (inneres/äußeres Single), `tests/test_board.py`
* Je eine Zeile in `domain/games.py` und `live.html`
* Neu: `tests/test_around_the_clock.py`, `..._session.py`, `..._browser.py`
* `docs/bedienung.md` (Abschnitt Around the Clock)
* Feature-Dateien: keine

## Work

* [x] Inneres und äußeres Single aus der Position unterscheiden, auch bei korrigierten und ergänzten Darts
* [x] Regeln für Felder, Reihenfolgen, Bull und die genannten Modi
* [x] Zufall: Startwert als Option speichern; "laufend neu ziehen" (Vorgabe) oder "einmal mischen"; Vorschau nur bei "einmal mischen"
* [x] Vorgaben: Double, bis getroffen, 1 bis 20, mit Bull
* [x] Spielstand mit Ziel, nächsten 3 Zielen, offenen Zielen, Treffern/Darts, Legs
* [x] Ergebnis: Rangliste, Darts, Trefferquote gesamt und je Ziel
* [x] Ansage 2 s nach dem Wechsel: `du-brauchst`, ggf. `double`/`triple`/`inner`/`outer`, Zahl oder `bull`

## Verification

* [x] Bei "bis getroffen" gilt der Dart nach einem Treffer dem nächsten Ziel, nach dem letzten zählen weitere nicht
  **Note:** `tests/test_around_the_clock.py`
* [x] Double zählt nicht als Single, "25" nicht als Double-Bull
  **Note:** `tests/test_around_the_clock.py`
* [x] "20 bis 1" beginnt mit Bull; Triple hat kein Bull
  **Note:** `tests/test_around_the_clock.py`
* [x] Ein nicht geschafftes Ziel kommt nach allen anderen offenen wieder
  **Note:** `tests/test_around_the_clock.py`; bei "laufend neu ziehen" siehe Abweichungen
* [x] Fehlende Darts beim Ziehen zählen als Fehlwurf
  **Note:** `tests/test_around_the_clock.py`
* [x] Nach Neustart und Rückgängig kommt in beiden Zufallsarten dasselbe Ziel
  **Note:** `tests/test_around_the_clock_session.py`
* [x] Browser: ein Spiel zu zweit mit Korrektur, Rückgängig und Ergebnis
  **Note:** `tests/test_around_the_clock_browser.py`, Windows-Lauf 53286780420
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** Windows-Lauf 53286780420; `ruff check src tests tools`, ohne Pfade meldet es Fehler in alten Prototypen unter `.agents/changes/`

## Abweichungen

* "laufend neu ziehen": je Spieler in Runden, jedes offene Ziel einmal, das eben verfehlte nicht sofort wieder. Ein verfehltes Ziel kann deshalb vor früher verfehlten wiederkommen, nicht zwingend "nach allen anderen offenen"
* Ansage bei Bull mit Feld Double: "double bull", sonst "bull"
* Rangliste nach Legs und offenen Zielen: Treffer aus dem letzten Leg

## Notizen

* Eigene Folge je Spieler bei "laufend neu ziehen", gemeinsame bei "einmal mischen"
