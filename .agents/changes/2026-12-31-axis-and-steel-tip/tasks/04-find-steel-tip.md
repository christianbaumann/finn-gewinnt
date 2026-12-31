---
id: 04
status: done
dependencies: []
---

# Task 04: Sichtbare Stahlspitze finden

**Ergebnis:** `find_steel_tip` liefert zu einer Dartachse den Bildpunkt der sichtbaren Stahlspitze oder nichts. Trefferquote und Fehlfunde an echten Würfen sind bekannt. Die Erkennung nutzt es noch nicht.

## References

* `design.md#lösung`: B
* `design.md#ort-der-spitzensuche`
* `design.md#abbruch-bei-b`
* Neu: `src/finn_gewinnt/vision/steel_tip.py`, `tests/test_steel_tip.py`
* Nur lesen: `src/finn_gewinnt/vision/dart_axis.py` (`find_dart_axis`, `change_mask`), `src/finn_gewinnt/vision/calibration.py` (`ImageLine`)
* Bilder: `tests/fixtures/real-*`, `dart-*`, `data/turns*`
* Feature-Dateien: keine

## Work

* [x] An Achsen richtig erkannter Würfe ansehen, wie sich die Spitze auf hellen, dunklen, roten und grünen Feldern abhebt
* [x] Schnittstelle für Task 05: Bilder vorher und nachher, Kalibrierung und Achse hinein, Bildpunkt oder `None` heraus
  **Notiz:** `find_steel_tip(before, after, calibration, axis)`
* [x] Suche in Verlängerung der Achse, etwa 30 px weit. Im Zweifel `None`
  **Notiz:** 35 px, weil ein Ende auf den letzten 6 px nicht zählt
* [x] Tests mit echten Bildausschnitten: Spitze sichtbar, verdeckt, Draht oder Schatten in der Verlängerung
  **Notiz:** Draht und Schatten sind in ein echtes Bild gezeichnet

## Verification

* [ ] cam2 von `real-beside-stuck-3` mit einer von Hand gesetzten Achse: höchstens 1 mm neben der abgelesenen Spitze
  **Notiz:** Nicht erreicht, unabhängig geprüft: 1,8 mm, Feld 13 richtig. Von 147 verschobenen Handachsen liegt keine unter 1 mm. Die Spur endet etwa 3 px zu früh (Unterschied 24, `MIN_DIFF` 25). Mit `MIN_DIFF` 20 oder 22 läuft sie bis T13. Kein allgemeiner Fehler in eine Richtung, daher nicht nachgestellt
* [x] cam3 von `real-beside-stuck-3` (Spitze verdeckt): `None`
  **Notiz:** Mit der heutigen Achse. Nach Task 03 neu prüfen
* [x] Messung an richtig erkannten echten Würfen als Notiz: Anteil gefundener Spitzen, Abstand zum Treffer (Median, 90 %), Fehlfunde über 5 mm, getrennt nach Feldfarbe
  **Notiz:** 345 Würfe, 1010 Achsen, zweimal unabhängig gemessen, erste Messung:

  | Feld | gefunden | Median | 90 % | über 5 mm |
  |---|---|---|---|---|
  | alle | 41 % | 2,3 mm | 5,6 mm | 15 % |
  | schwarz | 62 % | 2,2 mm | 5,2 mm | 12 % |
  | weiß | 22 % | 2,2 mm | 6,9 mm | 16 % |
  | rot | 28 % | 2,7 mm | 4,5 mm | 6 % |
  | grün | 19 % | 1,5 mm | 5,1 mm | 14 % |
  | außerhalb der Wertung | 45 % | 3,4 mm | 12,7 mm | 42 % |

* [x] Klare Empfehlung als Notiz, ob die Genauigkeit für Entscheidungen am Draht reicht
  **Notiz:** Reicht allein nicht. Höchstens 2 mm neben dem Draht nennt die Spitze nur in 43 von 52 Fällen das richtige Feld. Task 05 misst gegen A
* [x] Rechenzeit je Kamera unter 10 ms
  **Notiz:** höchstens 2,4 ms, Median 0,4 ms
* [x] `test_steel_tip.py` und Ruff ohne Fehler, Erkennung unverändert
  **Notiz:** auch unter Windows grün (Lauf 53013364509)
