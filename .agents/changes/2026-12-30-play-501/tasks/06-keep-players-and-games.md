---
id: 06
status: todo
dependencies:
- 04
---

# Task 06: Spieler speichern und Spiel fortsetzen

**Ergebnis:** Spieler müssen nur einmal angelegt werden, und ein laufendes Spiel geht nach einem Neustart weiter.

## References

* `design.md#speicher`
* `design.md#schnittstelle`
* `design.md#json-dateien-statt-datenbank`
* Neu: `src/finn_gewinnt/game_storage.py`, `web/static/players.js`, `tests/test_game_storage.py`
* `src/finn_gewinnt/web/session.py`, `web/live_app.py`, `web/server.py`, `web/static/live.html`
* Feature-Dateien: keine

## Work

* [ ] Spiele nach jeder Änderung an den Aufnahmen nach `data/games/<Zeit>.json` schreiben, mit Stand `läuft`, `fertig` oder `abgebrochen`. Erst in eine Nebendatei, dann umbenennen
* [ ] Beim Start das laufende Spiel laden. Unlesbare Dateien melden und überspringen
* [ ] `GET` und `POST /api/players`, `DELETE /api/players/{name}`, Ablage in `data/players.json`
* [ ] Spielstart: gespeicherte Spieler auswählen, neue anlegen, entfernen
* [ ] Schreibfehler melden, das Spiel läuft weiter
* [ ] `docs/bedienung.md`: Ablage und Fortsetzen

## Verification

* [ ] Neustart mitten im Leg: Spieler, Rest, Legs und wer wirft sind unverändert
* [ ] Geladene Aufnahmen behalten Feld, Position, Sicherheit und Korrektur
* [ ] Ein beendetes oder abgebrochenes Spiel startet nicht erneut
* [ ] Doppelte und leere Namen werden abgelehnt. Entfernen eines Spielers lässt gespeicherte Spiele unverändert
* [ ] Namen mit Umlauten und Sonderzeichen bleiben erhalten und erscheinen im Browser als Text, nicht als HTML
* [ ] Alle Tests und der Linter laufen fehlerfrei
