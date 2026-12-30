---
id: 08
status: todo
dependencies:
- 04
---

# Task 08: Ansagen abspielen

**Ergebnis:** Das Spiel sagt Beginn, Punkte, Überworfen, Finish und den Rest des Nächsten an. Fehlende Dateien bleiben still.

## References

* `design.md#ansagen`
* `design.md#ansagen-in-python-bestimmen`
* `design.md#schnittstelle`
* Neu: `src/finn_gewinnt/web/calls.py`, `web/static/calls.js`, `tests/test_calls.py`
* `src/finn_gewinnt/web/session.py`, `web/live_app.py`, `web/static/live.html`
* Feature-Dateien: keine

## Work

* [ ] Aus altem und neuem Spielstand die Ansagen laut Tabelle bestimmen, Tests zuerst
* [ ] `calls` im Zustand mit fortlaufender Nummer, Dateinamen und Wartezeit. Nur die letzten behalten
* [ ] Browser spielt neue Ansagen nacheinander, beim Laden keine alten
* [ ] Sperrt der Browser den Ton, einen Hinweis mit Knopf zeigen

## Verification

* [ ] 3 Darts mit 85 Punkten: "85". 2 Darts gezogen: keine Punkte
* [ ] Überworfen: sofort "0". Finish: sofort "Game Shot", beim letzten Leg "Game Shot and the Match"
* [ ] Nach dem Wechsel bei Rest 121 nach 2 s "Du brauchst 121", bei 169 und 180 nichts
* [ ] Eine Korrektur der vollen Aufnahme sagt die neuen Punkte an, eine Korrektur ohne andere Punkte nichts
* [ ] Neu laden wiederholt keine Ansage, eine fehlende Datei hält die folgenden nicht auf
* [ ] Browsertest mit erzeugten Tondateien: die richtigen Dateien werden abgerufen
* [ ] Alle Tests und der Linter laufen fehlerfrei
