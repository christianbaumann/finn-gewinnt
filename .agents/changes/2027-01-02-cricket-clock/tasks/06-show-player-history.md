---
id: 06
dependencies:
- 01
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

* [ ] Alle lesbaren Spieldateien lesen, unlesbare überspringen und loggen; nur beendete zählen
* [ ] Spiele und letzte 30 für jede Spielart, Werte je Spielart als eigene Funktion in `history.py`, hier 501
* [ ] Siege und Quote nur aus Spielen ab 2 Spielern
* [ ] `GET /api/history?player=`, `DELETE /api/history/{spiel}`; Namen prüfen, nur Dateien unter `games/`, das laufende Spiel nicht
* [ ] Aufklappbarer Bereich auf der Live-Seite, Löschen mit Rückfrage
* [ ] Backlog-Eintrag "Langzeitstatistik je Spieler" entfernen

## Verification

* [ ] Alte 501-Dateien ohne `type` erscheinen im Verlauf
* [ ] Laufende und abgebrochene Spiele zählen nicht
* [ ] Nach dem Löschen fehlt das Spiel bei allen Mitspielern und die Werte sind neu berechnet
* [ ] Das laufende Spiel und Pfade außerhalb von `games/` werden abgelehnt
* [ ] Simulation und Kamerabetrieb haben getrennte Verläufe
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` laufen fehlerfrei
