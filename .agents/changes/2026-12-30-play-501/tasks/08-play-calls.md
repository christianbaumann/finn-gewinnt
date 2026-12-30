---
id: 08
status: done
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

* [x] Aus altem und neuem Spielstand die Ansagen laut Tabelle bestimmen, Tests zuerst
* [x] `calls` im Zustand mit fortlaufender Nummer, Dateinamen und Wartezeit. Nur die letzten behalten
* [x] Browser spielt neue Ansagen nacheinander, beim Laden keine alten
* [x] Sperrt der Browser den Ton, einen Hinweis mit Knopf zeigen

## Verification

* [x] 3 Darts mit 85 Punkten: "85". 2 Darts gezogen: keine Punkte
* [x] Überworfen: sofort "0". Finish: sofort "Game Shot", beim letzten Leg "Game Shot and the Match"
* [x] Nach dem Wechsel bei Rest 121 nach 2 s "Du brauchst 121", bei 169 und 180 nichts
* [x] Eine Korrektur der vollen Aufnahme sagt die neuen Punkte an, eine Korrektur ohne andere Punkte nichts
* [x] Neu laden wiederholt keine Ansage, eine fehlende Datei hält die folgenden nicht auf
* [x] Browsertest mit erzeugten Tondateien: die richtigen Dateien werden abgerufen
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_calls.py`, `tests/test_browser.py`, Zweitprüfung. Commits `d944e9e`, `e359fb4`, `ed02d9d`, `0876f3e`. Hörbar an echten Lautsprechern und Tonsperre in Safari: Task 09.

**Ergänzungen:** "You require" (statt "Du brauchst"). Zurückholen sagt nichts an. Offen: eine schon wartende Punktansage spielt auch nach Korrektur oder Rückgängig.
