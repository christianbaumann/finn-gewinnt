---
id: 19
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

* [ ] Echte Aufnahmen mit bestätigter Position nachrendern, Neigung und Drehung je Wurf an die Bilder anpassen. `data/` liegt nicht in Git: in einem Worktree den Pfad zum Hauptordner übergeben
* [ ] Anteil mit 3 Dartachsen und Quote für echte und nachgebaute Würfe gegenüberstellen, auf denselben Würfen
* [ ] Bildpaare echt und künstlich für den Nutzer, darunter die 14 falsch erkannten
* [ ] Bei Abweichung Modell, Kameralage oder Licht nachbessern
* [ ] Ergebnis in `docs/genauigkeit.md`

## Verification

* [ ] Anteil mit 3 Dartachsen weicht höchstens 10 Prozentpunkte vom echten ab
* [ ] Quote weicht höchstens 3 Prozentpunkte von der echten ab
* [ ] (manual testing required) Der Nutzer hält die Bildpaare für gleichwertig
* [ ] Bei verfehlten Grenzen: Ursachen dokumentiert, Abbruch oder Nachbessern mit dem Nutzer entschieden
* [ ] Alle Tests und der Linter laufen fehlerfrei
