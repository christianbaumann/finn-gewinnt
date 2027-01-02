---
id: 06
dependencies:
- 01
status: done
---

# Task 06: Verlauf je Spieler mit 501

**Ergebnis:** Je Spieler sind über alle gespeicherten Spiele Siege, Average, höchstes Finish und Doppelquote zu sehen, dazu die letzten 30 Spiele, einzeln löschbar.

## References

* `design.md#verlauf-je-spieler`, `design.md#schnittstelle`
* Neu: `domain/history.py`, `web/history_app.py`, `web/static/history.js`
* `game_storage.py` (Spiele auflisten, löschen)
* Je eine Stelle in `web/live_app.py` und `live.html`
* Neu: `tests/test_history.py`, `tests/test_history_browser.py`; `tests/test_game_storage.py`
* `docs/bedienung.md`, `backlog.md`
* Feature-Dateien: keine

## Work

* [x] Alle lesbaren Spieldateien lesen, unlesbare überspringen und loggen; nur beendete zählen
* [x] Spiele und letzte 30 für jede Spielart, Werte je Spielart als eigene Funktion in `history.py`, hier 501
* [x] Siege und Quote nur aus Spielen ab 2 Spielern
* [x] `GET /api/history?player=`, `DELETE /api/history/{spiel}`; Namen prüfen, nur Dateien unter `games/`, das laufende Spiel nicht
* [x] Aufklappbarer Bereich auf der Live-Seite, Löschen mit Rückfrage
* [x] Backlog-Eintrag "Langzeitstatistik je Spieler" entfernen

## Verification

* [x] Alte 501-Dateien ohne `type` erscheinen im Verlauf
  **Note:** `tests/test_history.py`
* [x] Laufende und abgebrochene Spiele zählen nicht
  **Note:** `tests/test_history.py`
* [x] Nach dem Löschen fehlt das Spiel bei allen Mitspielern und die Werte sind neu berechnet
  **Note:** `tests/test_history.py`, `tests/test_history_browser.py`
* [x] Das laufende Spiel und Pfade außerhalb von `games/` werden abgelehnt
  **Note:** `tests/test_history.py`, dazu gegen einen Simulationsserver geprüft
* [x] Simulation und Kamerabetrieb haben getrennte Verläufe
  **Note:** `tests/test_history.py`
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
  **Note:** Windows-Lauf 53285374146; `ruff check src tests tools`, ohne Pfade meldet es Fehler in alten Prototypen unter `.agents/changes/`

## Abweichungen

* `GET /api/history` ohne `player` liefert die Namen aus beendeten Spielen
* Nur beendete Spiele sind löschbar; das noch angezeigte erst nach "Neues Spiel"

## Offen

* Offener Verlauf aktualisiert sich nicht bei Spielende, erst beim erneuten Öffnen
* Alle Spieldateien lesen dauert bei 1000 Spielen etwa 0,8 s; die Seite bricht nach 2 s ab
