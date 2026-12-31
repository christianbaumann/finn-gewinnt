---
id: 04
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

* [ ] An Achsen richtig erkannter Würfe ansehen, wie sich die Spitze auf hellen, dunklen, roten und grünen Feldern abhebt
* [ ] Schnittstelle für Task 05: Bilder vorher und nachher, Kalibrierung und Achse hinein, Bildpunkt oder `None` heraus
* [ ] Suche in Verlängerung der Achse, etwa 30 px weit. Im Zweifel `None`
* [ ] Tests mit echten Bildausschnitten: Spitze sichtbar, verdeckt, Draht oder Schatten in der Verlängerung

## Verification

* [ ] cam2 von `real-beside-stuck-3` mit einer von Hand gesetzten Achse: höchstens 1 mm neben der abgelesenen Spitze
* [ ] cam3 von `real-beside-stuck-3` (Spitze verdeckt): `None`
* [ ] Messung an richtig erkannten echten Würfen als Notiz: Anteil gefundener Spitzen, Abstand zum Treffer (Median, 90 %), Fehlfunde über 5 mm, getrennt nach Feldfarbe
* [ ] Klare Empfehlung als Notiz, ob die Genauigkeit für Entscheidungen am Draht reicht
* [ ] Rechenzeit je Kamera unter 10 ms
* [ ] `test_steel_tip.py` und Ruff ohne Fehler, Erkennung unverändert
