---
id: 06
status: done
dependencies:
- 05
---

# Task 06: Gesamtwirkung belegen

**Ergebnis:** Doku und Tests nennen dieselben, an den berichtigten Aufnahmen gemessenen Zahlen und die noch offenen Würfe.

## References

* `design.md#abnahme`
* `design.md#ablauf`
* `docs/genauigkeit.md`: neuer Abschnitt am Ende, Hinweis im Abschnitt "Falsch gelesene Würfe"
* `CLAUDE.md`: Hinweise zu `dart_axis.py`, `locate.py` und `scene.recognize`, falls sich Regeln geändert haben
* `tests/test_real.py`: verbliebene `xfail`
* Feature-Dateien: keine

## Work

* [x] Berichtigte Aufnahmen auswerten: `a492bfb` (vor den letzten Korrekturen), `de1c934` und den neuen Stand, parallel
  **Notiz:** 342, 345 und 345 von 347
* [x] Abschnitt in `genauigkeit.md`: Befund zu den 17 Würfen, Zahlen vorher und nachher, Wirkung von A und B getrennt, Grenzen der Schwellwerte. Bei Abbruch von B: warum
* [x] Im bisherigen Abschnitt auf die berichtigten Zahlen verweisen, der D20-Wurf war kein Fehler der Erkennung
* [x] Liste der offenen Würfe an den Nutzer, vor dem PR
  **Notiz:** `turns` 20261229-152512-030 Dart 3 (0 wird 5), `turns-check` 20261229-160904-022 Dart 2 (T15 wird 15), beide "knapp", Ursache nicht untersucht

## Verification

* [x] Mindestens 190/191, 69/70 und 86/86, kein falscher Treffer "sicher"
* [x] Jeder `real-*` ist richtig oder `xfail` mit Ursache, Doku und Tests stimmen überein
  **Notiz:** alle 8 richtig, kein `xfail`
* [x] Ergebnis je Dart samt Ruhe unter 1 s
  **Notiz:** höchstens 0,62 s, bei Last auf dem Rechner einzelne Messungen bis 0,95 s
* [x] Windows-Lauf in GitHub Actions auf dem Feature-Branch grün
  **Notiz:** Lauf 53050647953, die sechs Testdateien der Erkennung. Die ganze Suite läuft im PR
