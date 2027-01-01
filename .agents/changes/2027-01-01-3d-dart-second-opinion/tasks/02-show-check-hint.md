---
id: 02
status: open
dependencies: []
---

# Task 02: Prüfhinweis anzeigen und auswerten

**Ergebnis:** Ein Treffer mit Prüfhinweis erscheint in der Live-Ansicht als "bitte prüfen". `evaluate` nennt Fehler ohne Hinweis und unnötige Hinweise. Noch setzt die Erkennung keinen Hinweis.

## References

* `design.md#ablauf`
* `design.md#schnittstellen`
* `design.md#abnahme`
* `src/finn_gewinnt/vision/locate.py` (nur `Hit`), `src/finn_gewinnt/domain/turn.py` (`Dart`)
* `src/finn_gewinnt/web/session.py` (`step`, `_dart_state`), `src/finn_gewinnt/game_storage.py` (`_dart_entry`, `_dart`)
* `src/finn_gewinnt/accuracy.py` (`Throw`, `format_report`)
* `src/finn_gewinnt/web/static/live.js` (`showDarts`), `live.html`
* `tests/test_turn.py`, `test_session.py`, `test_game_storage.py`, `test_accuracy.py`, `test_browser.py`
* `docs/bedienung.md`
* Feature-Dateien: keine

## Work

* [ ] `Hit.check` und `Dart.check`, Vorgabe `False`
* [ ] Hinweis durch `LiveSession` bis zum Zustand von `/api/state`, nach einer Korrektur entfällt er
* [ ] Live-Ansicht: gut sichtbarer Text in der Zeile des Darts, keine Ansage
* [ ] Im Spiel gespeicherte Darts behalten den Hinweis, alte Spiele ohne das Feld bleiben lesbar
* [ ] `evaluate`: Anzahl der Hinweise, Fehler ohne Hinweis, unnötige Hinweise je 100 Darts, Hinweis auch in der Fehlerliste
* [ ] Bedienung: was der Hinweis bedeutet und was zu tun ist

## Verification

* [ ] Ein Treffer mit Hinweis zeigt "bitte prüfen", einer ohne nicht
* [ ] Nach der Korrektur ist der Hinweis weg
* [ ] Nach "Rückgängig" und nach Neustart stimmt der Hinweis noch
* [ ] `evaluate` zählt an einem Beispiel mit richtigem und falschem Treffer, je mit und ohne Hinweis, richtig
* [ ] Ohne Hinweise unterscheiden sich Anzeige und Quote nicht von heute
* [ ] Genannte Testdateien und Ruff ohne Fehler, Browsertest auch unter Windows
