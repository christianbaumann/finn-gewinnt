---
id: 01
dependencies: []
---

# Task 01: Schwarze Kamera in `Scene` ausschließen

**Ergebnis:** Liefert eine Kamera nur schwarze Bilder, erkennt die Auswertung Treffer und das Ziehen mit den übrigen Kameras, auch nach ihrer Rückkehr. `Scene.black` nennt die betroffenen Kameras.

## References

* `design.md#schwarz-heißt-jeder-pixel-0`
* `design.md#erkennung-in-scene-nicht-in-livecameras`
* `design.md#rückkehr-zählt-ab-der-nächsten-leeren-scheibe`
* Geändert: `src/finn_gewinnt/vision/scene.py`, `tests/test_scene.py`, `tests/sequence.py` (bei Bedarf)
* Feature-Files: keine

## Work

* [ ] `Scene.black: frozenset[str]` ergänzen (Schnittstelle für Task 03): Kameras, deren aktuelles Bild `max() == 0` hat, sofort ab dem ersten Bild
* [ ] Schwarze Kameras wie `moved` nicht auswerten und nicht auf Verrutschen prüfen; `MIN_CAMERAS` zählt beide zusammen
* [ ] Rückkehr nach Design: `black` leert sich sofort, ausgewertet wird die Kamera erst ab der nächsten leeren Scheibe (Ziehen oder `next_turn`), bei leerer Scheibe ab dem nächsten ruhigen Bild
* [ ] Tests zuerst, mit den Bildfolgen aus `tests/sequence.py`

## Verification

* [ ] Kamera wird im Lauf schwarz: `black` nennt sie, sie steht nicht in `moved`, der nächste Dart zählt mit 2 Kameras
* [ ] Schwarz ab dem ersten Bild: ebenso
* [ ] Rückkehr mit steckendem Dart: kein "Hand im Bild", das Ziehen wird erkannt, danach zählt die Kamera wieder
* [ ] Rückkehr bei leerer Scheibe: der nächste Dart nutzt wieder alle 3 Kameras
* [ ] Weniger als 2 nutzbare Kameras: keine Treffer
* [ ] `test_scene.py`, `test_recorded.py`, `test_session.py` und Ruff ohne Fehler
