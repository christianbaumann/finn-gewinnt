---
id: 07
dependencies:
- 05
---

# Task 07: Genauigkeit messen

Ein Befehl wertet gespeicherte Würfe aus und zeigt, ob das Ziel von 95 % erreicht ist.

## References

* `design.md#ziel`
* `design.md#sicherheit-eines-treffers`
* `design.md#risiken`

## Work

* [ ] Befehl in `cli.py`: alle geprüften Würfe neu auswerten, Trefferquote, Laufzeit und Fehlerliste ausgeben
* [ ] Fehler nach Status, Kamerazahl und Abstand zur Feldgrenze gruppieren
* [ ] Mit dem Nutzer 100 Testwürfe bei verschiedenem Tageslicht aufnehmen
* [ ] Erkennung und Startwerte anhand der Fehler verbessern, danach mit neuen Würfen gegenprüfen
* [ ] Ergebnis und Messbedingungen in `README.md` festhalten

## Verification

* [ ] Der Befehl liefert bei gleichen Daten immer dasselbe Ergebnis
* [ ] Mindestens 95 von 100 Würfen haben ohne Korrektur das richtige Feld, `unklar` zählt als falsch
* [ ] Die Quote gilt auch für mindestens 30 Würfe, die nicht zum Nachbessern dienten
* [ ] Das Ergebnis liegt pro Dart unter 1 s vor
* [ ] Wird das Ziel verfehlt, sind Quote und Hauptursachen dokumentiert und mit dem Nutzer besprochen
* [ ] Alle Tests und der Linter laufen fehlerfrei
