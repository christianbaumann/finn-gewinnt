---
id: 07
dependencies:
- 05
- 09
- 10
- 11
- 12
- 13
- 21
---

# Task 07: Genauigkeit messen

Ein Befehl wertet gespeicherte Würfe aus und zeigt, ob das Ziel von 95 % erreicht ist.

## References

* `design.md#ziel`
* `design.md#sicherheit-eines-treffers`
* `design.md#risiken`
* `design.md#gegenprobe-mit-neuen-würfen`
* `synthetic-throws.md#echte-gegenprobe`
* `docs/genauigkeit.md`: Ergebnis der Messung
* Feature-Dateien: keine

## Work

* [x] Befehl in `cli.py`: alle geprüften Würfe neu auswerten, Trefferquote, Laufzeit und Fehlerliste ausgeben
  **Note:** Befehl `evaluate` (`measure` ist die Bildratenmessung). Ergänzte Abpraller und gelöschte Treffer zählen nicht als Wurf, da nicht erkennbar bzw. kein Dart
* [x] Fehler nach Status, Kamerazahl und Abstand zur Feldgrenze gruppieren
* [-] Mit dem Nutzer 100 Testwürfe bei verschiedenem Tageslicht aufnehmen
  **Note:** 191 Würfe bestätigt; Lichtbedingungen auf Wunsch des Nutzers nicht dokumentiert
* [-] Erkennung und Startwerte anhand der Fehler verbessern, danach mit neuen Würfen gegenprüfen
  **Note:** Suche neben der Wertung, wenn innen nichts gefunden wird; Spitzenabstand paralleler Linien 20 statt 4 mm. Alle Kameras: 183/191 und 67/70. Die Würfe in `data/turns-check` dienten damit zum Nachbessern, Gegenprobe in `data/turns-check2`: 76/86 = 88,4 %, verfehlt. Nach Task 11, 12, 13 und 21 nächste Gegenprobe mit 100 neuen Würfen in `data/turns-check3`
* [ ] Mit 2 bis 3 möglichst verschiedenen anderen Dartsätzen je ca. 30 Würfe aufnehmen, je Satz ein eigener Ordner
* [ ] Ergebnis und Messbedingungen in `docs/genauigkeit.md` festhalten, Quote in `README.md` anpassen

## Verification

* [x] Der Befehl liefert bei gleichen Daten immer dasselbe Ergebnis
  **Note:** `test_same_data_gives_same_result`; zwei Läufe über `data/turns` ohne Unterschied (außer Zeitmessung)
* [ ] Mindestens 95 von 100 Würfen haben ohne Korrektur das richtige Feld, `unklar` zählt als falsch
  **Note:** Verfehlt: 175/191 = 91,6 %. Dart 3 der Aufnahme 13 war laut Nutzer ein Abpraller, als gelöschter Treffer nachgetragen
* [ ] (manual testing required) Die Quote gilt auch für 100 Würfe in `data/turns-check3`, die nicht zum Nachbessern dienten
* [ ] (manual testing required) Je anderem Dartsatz liegt eine eigene Quote vor, auffällige Sätze sind mit dem Nutzer besprochen
* [x] Das Ergebnis liegt pro Dart unter 1 s vor
  **Note:** Vorläufig: max. 0,50 s bei 191 Würfen
* [-] Wird das Ziel verfehlt, sind Quote und Hauptursachen dokumentiert und mit dem Nutzer besprochen
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** volle Suite, `ruff check`, `ruff format --check`
