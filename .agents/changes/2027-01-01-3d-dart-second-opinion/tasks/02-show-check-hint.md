---
id: 02
status: done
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

* [x] `Hit.check` und `Dart.check`, Vorgabe `False`
* [x] Hinweis durch `LiveSession` bis zum Zustand von `/api/state`, nach einer Korrektur entfällt er
* [x] Live-Ansicht: gut sichtbarer Text in der Zeile des Darts, keine Ansage
* [x] Im Spiel gespeicherte Darts behalten den Hinweis, alte Spiele ohne das Feld bleiben lesbar
* [x] `evaluate`: Anzahl der Hinweise, Fehler ohne Hinweis, unnötige Hinweise je 100 Darts, Hinweis auch in der Fehlerliste
* [x] Bedienung: was der Hinweis bedeutet und was zu tun ist

## Verification

* [x] Ein Treffer mit Hinweis zeigt "bitte prüfen", einer ohne nicht
  * **Note:** `test_dart_to_check_is_marked_until_corrected` (Windows, [Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53128891098))
* [x] Nach der Korrektur ist der Hinweis weg
  * **Note:** derselbe Browsertest, `test_hint_is_shown_until_the_dart_is_corrected`
* [x] Nach "Rückgängig" und nach Neustart stimmt der Hinweis noch
  * **Note:** `test_hint_survives_undo_and_restart`
* [x] `evaluate` zählt an einem Beispiel mit richtigem und falschem Treffer, je mit und ohne Hinweis, richtig
  * **Note:** `test_report_counts_hints_and_errors_without_one`, von Hand nachgerechnet
* [x] Ohne Hinweise unterscheiden sich Anzeige und Quote nicht von heute
  * **Note:** `evaluate` alt gegen neu: 190/191, 69/70, 86/86, einziger Unterschied ist die neue Zeile "Prüfhinweise"
* [x] Genannte Testdateien und Ruff ohne Fehler, Browsertest auch unter Windows
  * **Note:** Mac und Windows, 129 Tests im Windows-Lauf
