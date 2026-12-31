---
id: 05
status: done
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

* [x] Fehlschlagende Tests in `test_locate.py`: Spitze jenseits des Drahts entscheidet. Fern vom Draht, ohne Spitze oder bei Widerspruch zu den Achsen ändert sich nichts
  **Notiz:** Nur für den Versuch, mit dem Abbruch entfernt
* [x] `locate` nimmt gesehene Spitzen entgegen, `recognize` sucht sie nur, wenn der Treffer nahe am Draht liegt
  **Notiz:** Nur für den Versuch, mit dem Abbruch entfernt
* [x] Wirkung gegen den Stand ohne Spitze messen: echte, gestörte Würfe und `real-*`
* [x] Entscheiden nach `design.md#abbruch-bei-b`. Bei Abbruch `steel_tip.py` samt Tests entfernen und die Messwerte für Task 06 notieren
  **Notiz:** B abgebrochen, `steel_tip.py` und Tests entfernt

## Verification

* [x] Messwerte mit und ohne Spitze nebeneinander als Notiz, die Entscheidung folgt daraus
  **Notiz:** Spitze zählt bis 2 mm neben dem Draht und bis 3 mm neben dem Schnittpunkt der Achsen:

  | | nur A | A und B |
  |---|---|---|
  | `turns` | 190/191 | 187/191 |
  | `turns-check` | 69/70 | 70/70 |
  | `turns-check2` | 86/86 | 86/86 |
  | `real-*` | 8/8 | 8/8 |
  | 20 Verschiebungen unter 1 px | 6814/7100 | 6770/7100 |
  | Helligkeit, Rauschen, JPEG, Unschärfe (je 710) | 698, 698, 701, 703 | 691, 694, 697, 698 |
  | Nr. 7 gestört | 33/40 | 33/40 |

  Neu falsch: `turns` 151749-012 Dart 3, 152531-031 Dart 1, 152647-034 Dart 1. Neu richtig: `turns-check` 160904-022 Dart 2. Fünf weitere Varianten (Draht 2 oder 3 mm, Achsen 3 oder 6 mm) sind ebenfalls schlechter. Unabhängig nachgebaut mit demselben Ergebnis: Das Ende der Spur ist oft nicht der Einstich. Nur zu zählen, wenn zwei Kameras dasselbe Feld sehen, schadet nicht, bringt aber auch nichts
* [x] `real-*`: alle 8 richtig, sonst `real-beside-stuck-3` als `xfail` mit geprüfter Ursache
  **Notiz:** 8/8 ohne B
* [x] Ein Treffer durch die Spitze ist nie "sicher"
  **Notiz:** entfällt mit B
* [x] Echte Würfe (`evaluate` mit `data/` aus dem Haupt-Checkout): mindestens 190, 69 und 86 richtig, kein falscher Treffer "sicher". Neu richtige und neu falsche als Notiz
  **Notiz:** Ohne B: 190, 69 und 86, 0 falsch "sicher"
* [x] Neue Schwellwerte um ±10 und ±20 % geändert halten die Mindestwerte
  **Notiz:** entfällt mit B
* [x] Gestörte Bilder (Verschiebung unter 1 px, Helligkeit, Rauschen, JPEG, Unschärfe): nicht weniger richtig als vorher
  **Notiz:** entfällt mit B. Schon vor Task 02 vorhanden: Bei einer Verschiebung wird `turns-check2` 20261229-164000-009 Dart 3 als 18 "sicher" gelesen statt D18
* [x] Ergebnis je Dart samt Ruhe unter 1 s
  **Notiz:** höchstens 0,61 s
* [x] `test_steel_tip.py`, `test_dart_axis.py`, `test_real.py`, `test_recorded.py`, `test_synthetic.py`, `test_scene.py`, `test_locate.py` und Ruff ohne Fehler
  **Notiz:** `test_steel_tip.py` entfällt. Kein eigener Windows-Lauf: Code und Tests sind bis auf die entfernten Dateien gleich mit Lauf 53042446328
