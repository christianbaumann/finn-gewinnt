---
id: 01
status: done
dependencies: []
---

# Task 01: Alte Aufnahmen mit allen Kameras auswerten

**Ergebnis:** `evaluate` misst die 17 alten Würfe so, wie `live` sie heute auswertet. D20 in `20261229-151749-012` Dart 3 zählt richtig.

## References

* `design.md#befund-d20-alte-daten-kein-fehler-der-erkennung`
* `design.md#alte-aufnahmen-berichtigen`
* Geändert: `data/turns/*/meta.json` im Haupt-Checkout, nicht in Git. Kein Code, daher kein Branch
* `src/finn_gewinnt/storage.py`: `changed` je Dart
* Feature-Dateien: keine

## Work

* [x] Alle `meta.json` aus `data/turns` außerhalb des Repos sichern, Pfad notieren
  **Notiz:** `~/finn-gewinnt-sicherung/2026-12-31-turns-meta/`, 65 Dateien
* [x] In den 17 Würfen mit 2 Einträgen in `changed` die fehlende Kamera ergänzen, sonst nichts ändern
* [x] `evaluate` für `turns`, `turns-check` und `turns-check2` mit dem Stand von `main`, die drei Läufe parallel

## Verification

* [x] Kein Dart mit Bildern hat weniger als 3 Kameras in `changed`. Der Vergleich mit der Sicherung zeigt genau 17 geänderte Listen
  **Notiz:** Skriptvergleich mit der Sicherung, sonst kein Unterschied. Ausnahme: 20261229-151837-013 Dart 3 hat nur cam1, ist aber ein gelöschter Treffer und zählt in `evaluate` nicht
* [x] 190/191, 69/70 und 86/86 richtig, kein falscher Treffer "sicher"
  **Notiz:** `evaluate` mit `62d58ec`, `turns` vorher 185/191. Langsamster Dart samt Ruhe 0,63 s
* [x] D20-Wurf richtig, kein Wurf neu falsch
  **Notiz:** Neu richtig: 151749-012 Dart 3, 152512-030 Dart 1, 152835-039 Dart 2, 153029-044 Dart 2 und 3
