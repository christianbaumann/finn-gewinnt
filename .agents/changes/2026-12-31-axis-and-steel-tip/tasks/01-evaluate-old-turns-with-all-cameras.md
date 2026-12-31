---
id: 01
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

* [ ] Alle `meta.json` aus `data/turns` außerhalb des Repos sichern, Pfad notieren
* [ ] In den 17 Würfen mit 2 Einträgen in `changed` die fehlende Kamera ergänzen, sonst nichts ändern
* [ ] `evaluate` für `turns`, `turns-check` und `turns-check2` mit dem Stand von `main`, die drei Läufe parallel

## Verification

* [ ] Kein Dart mit Bildern hat weniger als 3 Kameras in `changed`. Der Vergleich mit der Sicherung zeigt genau 17 geänderte Listen
* [ ] 190/191, 69/70 und 86/86 richtig, kein falscher Treffer "sicher"
* [ ] D20-Wurf richtig, kein Wurf neu falsch
