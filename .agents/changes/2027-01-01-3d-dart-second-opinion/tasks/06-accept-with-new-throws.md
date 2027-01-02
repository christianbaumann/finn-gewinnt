---
id: 06
status: open
dependencies:
- 05
- 07
- 09
---

# Task 06: Abnahme mit 100 neuen Würfen

**Ergebnis:** Quote und Nutzen der Hinweise sind an 100 Würfen belegt, die nie zum Einstellen dienten, mit dem alten Stand im Vergleich.

## References

* `design.md#abnahme`
* `design.md#offen`
* `design.md#neue-würfe-nach-dem-bau`
* `docs/genauigkeit.md`: neuer Abschnitt am Ende
* Daten: `data/turns-check3` (neu, nicht in Git)
* Feature-Dateien: keine

## Work

* [ ] Der Nutzer wirft am Windows-Rechner mit 3 Kameras und Netzteil: `live --turns data/turns-check3` und verschiedenen Darts, darunter ein noch nie benutzter. Jede Aufnahme prüfen und bestätigen, auch fehlerfreie, dazwischen keine Codeänderung
* [ ] Getrennt davon 10 absichtlich schnelle Doppelwürfe in einem eigenen Ordner
* [ ] `evaluate` mit dem neuen Stand und mit `main` vor dieser Änderung an denselben Würfen
* [ ] Jeden Fehler ansehen und die Ursache nennen, nicht daran nachstellen
* [ ] Hinweise auswerten: nötige, unnötige, Fehler ohne Hinweis. Der Nutzer entscheidet danach, wie viele er braucht, Ergebnis in `design.md` eintragen
* [ ] Abschnitt in `genauigkeit.md`: Quote, Hinweise, Vergleich, Grenzen

## Verification

* [ ] Mindestens 100 bestätigte Würfe, mindestens 2 verschiedene Darts
* [ ] Mindestens 95 % richtig
* [ ] Höchstens 1 Fehler ohne Hinweis
* [ ] Höchstens 1 erfundener Dart
* [ ] Quote der Doppelwürfe als Notiz, ohne Grenze
* [ ] Nötige und unnötige Hinweise je 100 Darts als Notiz, Entscheidung des Nutzers dazu
* [ ] Ergebnis je Dart samt Ruhe unter 1 s am Windows-Rechner
* [ ] Eine verfehlte Grenze steht als solche in der Doku, der Nutzer entscheidet über den Merge
