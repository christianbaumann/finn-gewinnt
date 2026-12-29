---
id: 04
dependencies:
- 03
---

# Task 04: Aufnahme live anzeigen

Bis zu 3 geworfene Darts erscheinen ohne Zutun live im Browser, mit Punkten, Summe und Kamerabildern.

## References

* `design.md#ablauf`
* `design.md#live-anzeige`
* `design.md#aufnahme-endet-beim-ziehen-der-darts`
* `../../../docs/brainstorm/live-anzeige.png`

## Work

* [ ] `vision/scene.py`: ruhig, neuer Dart, Hand im Bild und Darts gezogen unterscheiden
* [ ] Vergleichsbild nur in ruhiger Szene laufend aktualisieren, damit wechselndes Licht keine Treffer auslöst
* [ ] `Turn` in `domain/turn.py` mit bis zu 3 Darts und Summe
* [ ] Live-Seite in `web/` nach dem Entwurf: Scheibe, Trefferliste, 3 Kamerabilder mit Dartachse, Knopf für die nächste Aufnahme
* [ ] Anzeige ohne Neuladen aktualisieren, Verbindungsabbruch sichtbar machen

## Verification

* [ ] Eine gespeicherte Bildfolge mit 3 Darts und anschließendem Ziehen ergibt genau 3 Treffer, danach eine leere neue Aufnahme
* [ ] Langsame Helligkeitsänderung und eine Hand vor der Scheibe erzeugen keinen Treffer
* [ ] Bewegung außerhalb der Scheibe erzeugt keinen Treffer
* [ ] Treffer erscheint unter 1 s, nachdem der Dart steckt
* [ ] Von Hand: 5 echte Aufnahmen laufen ohne Eingriff am Rechner durch
* [ ] Alle Tests und der Linter laufen fehlerfrei
