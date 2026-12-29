---
id: 02
dependencies:
- 01
---

# Task 02: Kameras im Browser kalibrieren

Kameras werden im Browser gewählt und mit 4 Klicks kalibriert. Ein Klick auf eine Stelle im Kamerabild zeigt danach Feld und Punkte.

## References

* `design.md#kalibrierung`
* `design.md#schnittstellen`
* `design.md#kalibrierung-mit-4-klicks-und-feinanpassung`
* `design.md#gespeicherte-bilder-zuschneiden`
* `kalibrierpunkte.png`
* `tests/fixtures/throw-01/`

## Work

* [x] `score_at` in `domain/board.py` mit genormten Scheibenmaßen als benannten Konstanten, Maße an der echten Scheibe gegenprüfen
  **Note:** An den Kamerabildern gemessen, Abweichung vom Design: Radien bis Drahtmitte statt Norm (Triple 96,5/107, Double 159,6/170,7, Bull 6,9/16,3). Absolute Größe nicht mit Lineal geprüft.
* [x] `Calibration` in `vision/calibration.py`: Umrechnung aus 4 Punkten, danach Feinanpassung an die Drähte. Linsenverzerrung nur ausgleichen, wenn die Abweichung es erfordert
  **Note:** Kein Ausgleich nötig: mit gemessenen Radien lag k1 bei etwa 0.
* [x] FastAPI-Anwendung in `web/` mit Vorschau, Auswahl von 3 Kameras und Klickführung für Draht 20/1, 6/10, 3/19, 11/14
* [x] Berechnete Feldgrenzen über das Kamerabild legen, Klick zeigt Feld und Punkte
* [x] Kalibrierung und Referenzbild in `storage.py` speichern
* [x] Zuschnitt auf die Scheibe mit Rand für gespeicherte Bilder, Versatz mitspeichern

## Verification

* [x] `score_at` ist für alle 20 Felder, Single, Double, Triple, 25, Bull und außerhalb getestet, auch an den Grenzen
  **Note:** `tests/test_board.py`
* [x] Mit den 3 leeren Bildern aus `tests/fixtures/throw-01/` weichen sichtbare Drahtkreuzungen höchstens 2 mm von der Norm ab
  **Note:** `test_wire_crossings_deviate_at_most_2_mm`. Kreuzungen von Claude in entzerrten Ausschnitten abgelesen (Ablesefehler ca. 0,5 mm)
* [x] Klicks mit 5 px Fehler ergeben nach der Feinanpassung dieselben Feldgrenzen innerhalb von 1 mm
  **Note:** `test_inaccurate_clicks_give_same_boundaries`; dazu 90 Zufallsversuche: 89 innerhalb 0,1 mm, 1 abgelehnt
* [x] Falsche Reihenfolge oder unbrauchbare Klicks werden abgelehnt und erklärt
  **Note:** `test_unusable_clicks_are_rejected_with_reason`, Browsertest. Alle um eine gerade Zahl Felder gedrehten Klicks sind nicht erkennbar, nur an den Zahlen im Overlay
* [ ] Von Hand: Feldgrenzen liegen bei allen 3 echten Kameras sichtbar auf den Drähten (manual testing required)
  **Note:** Claude hat es am Overlay von Live-Bildern geprüft, Sichtprüfung am Gerät offen.
* [x] Alle Tests und der Linter laufen fehlerfrei
  **Note:** 107 Tests, `ruff check`, `ruff format --check`
