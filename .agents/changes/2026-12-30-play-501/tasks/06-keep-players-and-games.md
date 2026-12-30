---
id: 06
status: done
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

* [x] Spiele nach jeder Änderung an den Aufnahmen nach `data/games/<Zeit>.json` schreiben, mit Stand `läuft`, `fertig` oder `abgebrochen`. Erst in eine Nebendatei, dann umbenennen
* [x] Beim Start das laufende Spiel laden. Unlesbare Dateien melden und überspringen
* [x] `GET` und `POST /api/players`, `DELETE /api/players/{name}`, Ablage in `data/players.json`
* [x] Spielstart: gespeicherte Spieler auswählen, neue anlegen, entfernen
* [x] Schreibfehler melden, das Spiel läuft weiter
* [x] `docs/bedienung.md`: Ablage und Fortsetzen

## Verification

* [x] Neustart mitten im Leg: Spieler, Rest, Legs und wer wirft sind unverändert
* [x] Geladene Aufnahmen behalten Feld, Position, Sicherheit und Korrektur
* [x] Ein beendetes oder abgebrochenes Spiel startet nicht erneut
* [x] Doppelte und leere Namen werden abgelehnt. Entfernen eines Spielers lässt gespeicherte Spiele unverändert
* [x] Namen mit Umlauten und Sonderzeichen bleiben erhalten und erscheinen im Browser als Text, nicht als HTML
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_game_storage.py`, `tests/test_session.py`, `tests/test_browser.py`, Zweitprüfung. Commits `3e1cfd7 97cb0b4`.

**Ergänzungen:** "Abwählen" nimmt aus der Aufstellung, "Entfernen" löscht den Namen. Namen "." und ".." abgelehnt. Schlägt "Beenden" beim Schreiben fehl, läuft das Spiel nach Neustart weiter (Hinweis in der Bedienung).
