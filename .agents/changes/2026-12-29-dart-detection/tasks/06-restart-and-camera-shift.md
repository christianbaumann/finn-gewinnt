---
id: 06
dependencies:
- 02
---

# Task 06: Neustart und verrutschte Kamera

Nach einem Neustart ist keine neue Kalibrierung nötig. Bewegt sich eine Kamera, warnt die Software, statt falsch zu zählen.

## References

* `design.md#kamera-zuordnung-über-referenzbilder`
* `design.md#warnung-bei-verrutschter-kamera`

## Work

* [ ] Kameras beim Start anhand der Referenzbilder den gespeicherten Kalibrierungen zuordnen
* [ ] Bei unklarer Zuordnung zur Auswahl von Hand führen
* [ ] Bewegungsprüfung in `vision/calibration.py` anhand fester Scheibenmerkmale, nur bei ruhiger Szene
* [ ] Warnung im Browser mit direktem Weg zur Neukalibrierung der betroffenen Kamera

## Verification

* [ ] Vertauschte Reihenfolge der 3 Kameras wird in allen 6 Varianten richtig zugeordnet
* [ ] Eine Bildverschiebung um 10 px löst die Warnung für die richtige Kamera aus
* [ ] Steckende Darts, eine Hand oder anderes Licht lösen keine Warnung aus
* [ ] Nicht passende Bilder führen zur Auswahl von Hand, nicht zu einer falschen Zuordnung
* [ ] Von Hand: Neustart nach Umstecken der USB-Kameras funktioniert ohne neue Klicks
* [ ] Alle Tests und der Linter laufen fehlerfrei
