---
id: 19
status: done
dependencies:
- 15
---

# Task 19: Künstliche Würfe mit echten vergleichen

Es ist belegt, ob künstliche Würfe den echten so weit gleichen, dass sich Verbesserungen daran lohnen. **Abbruchpunkt:** Sonst enden die künstlichen Würfe hier.

## References

* `synthetic-throws.md#echte-würfe-nachbauen`
* `synthetic-throws.md#zuerst-echte-würfe-nachbauen`
* Neu: `tools/synth/rebuild.py`, `tests/test_synth_rebuild.py`
* `tools/synth/camera.py`, `tools/synth/compose.py`: Korrekturen aus dem Vergleich
* `docs/genauigkeit.md`: Ergebnis
* Feature-Dateien: keine

## Work

* [x] Echte Aufnahmen mit bestätigter Position nachrendern, Neigung und Drehung je Wurf an die Bilder anpassen. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [x] Anteil mit 3 Dartachsen und Quote für echte und nachgebaute Würfe gegenüberstellen, auf denselben Würfen
* [x] Bildpaare echt und künstlich für den Nutzer, darunter die 14 falsch erkannten
* [x] Bei Abweichung Modell, Kameralage oder Licht nachbessern
* [x] Ergebnis in `docs/genauigkeit.md`

## Verification

* [x] Anteil mit 3 Dartachsen weicht höchstens 10 Prozentpunkte vom echten ab
  **Note:** 274 statt 273 von 347, unabhängig nachgerechnet
* [x] Quote weicht höchstens 3 Prozentpunkte von der echten ab
  **Note:** 330 statt 333 von 347, 95-%-Intervall der Abweichung -3,3 bis +1,6 Punkte
* [x] (manual testing required) Der Nutzer hält die Bildpaare für gleichwertig
  **Note:** Künstliche Darts sind erkennbar. Der Nutzer entschied am 2026-12-30: für die Fehlersuche weitermachen, Aussehen parallel nachbessern (Task 22)
* [x] Bei verfehlten Grenzen: Ursachen dokumentiert, Abbruch oder Nachbessern mit dem Nutzer entschieden
  **Note:** Grenzen eingehalten
* [x] Alle Tests und der Linter laufen fehlerfrei

## Notes

* Zahlen und Belastbarkeit: `docs/genauigkeit.md`
* Bei 2 von 26 angestoßenen Darts bewegt sich im Nachbau ein Dart, der echt stehen blieb. Beide Würfe werden trotzdem richtig erkannt.
