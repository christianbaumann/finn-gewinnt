---
id: 06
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

* [ ] Berichtigte Aufnahmen auswerten: `a492bfb` (vor den letzten Korrekturen), `de1c934` und den neuen Stand, parallel
* [ ] Abschnitt in `genauigkeit.md`: Befund zu den 17 Würfen, Zahlen vorher und nachher, Wirkung von A und B getrennt, Grenzen der Schwellwerte. Bei Abbruch von B: warum
* [ ] Im bisherigen Abschnitt auf die berichtigten Zahlen verweisen, der D20-Wurf war kein Fehler der Erkennung
* [ ] Liste der offenen Würfe an den Nutzer, vor dem PR

## Verification

* [ ] Mindestens 190/191, 69/70 und 86/86, kein falscher Treffer "sicher"
* [ ] Jeder `real-*` ist richtig oder `xfail` mit Ursache, Doku und Tests stimmen überein
* [ ] Ergebnis je Dart samt Ruhe unter 1 s
* [ ] Windows-Lauf in GitHub Actions auf dem Feature-Branch grün
