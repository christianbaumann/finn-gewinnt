---
id: 05
dependencies:
- 02
- 03
- 04
---

# Task 05: Stahlspitze entscheidet am Draht

**Ergebnis:** Liegt ein Treffer nahe am Draht, zählt das Feld der gesehenen Stahlspitze, höchstens als "knapp". Hilft das nicht messbar, bleibt die Erkennung beim Stand nach Task 02 und 03.

## References

* `design.md#lösung`: Regel in `locate`
* `design.md#wann-eine-spitze-zählt`
* `design.md#abbruch-bei-b`
* `design.md#abnahme`
* `src/finn_gewinnt/vision/locate.py`: `locate`, `Hit`
* `src/finn_gewinnt/vision/scene.py`: `recognize`, `_hit`
* `src/finn_gewinnt/vision/steel_tip.py` aus Task 04
* `tests/test_locate.py`, `tests/test_scene.py`, `tests/test_real.py`
* Feature-Dateien: keine

## Work

* [ ] Fehlschlagende Tests in `test_locate.py`: Spitze jenseits des Drahts entscheidet. Fern vom Draht, ohne Spitze oder bei Widerspruch zu den Achsen ändert sich nichts
* [ ] `locate` nimmt gesehene Spitzen entgegen, `recognize` sucht sie nur, wenn der Treffer nahe am Draht liegt
* [ ] Wirkung gegen den Stand ohne Spitze messen: echte, gestörte Würfe und `real-*`
* [ ] Entscheiden nach `design.md#abbruch-bei-b`. Bei Abbruch `steel_tip.py` samt Tests entfernen und die Messwerte für Task 06 notieren

## Verification

* [ ] Messwerte mit und ohne Spitze nebeneinander als Notiz, die Entscheidung folgt daraus
* [ ] `real-*`: alle 8 richtig, sonst `real-beside-stuck-3` als `xfail` mit geprüfter Ursache
* [ ] Ein Treffer durch die Spitze ist nie "sicher"
* [ ] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
* [ ] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
* [ ] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
* [ ] Ergebnis je Dart samt Ruhe unter 1 s
* [ ] `test_steel_tip.py`, `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
