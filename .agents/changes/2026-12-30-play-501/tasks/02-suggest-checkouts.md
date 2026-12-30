---
id: 02
status: done
dependencies: []
---

# Task 02: Checkout-Vorschlag

**Ergebnis:** Zu jedem Rest gibt es einen üblichen Weg zum Double, passend zu den verbleibenden Darts, oder keinen.

## References

* `design.md#oberfläche`
* `design.md#ansagen`
* Neu: `src/finn_gewinnt/domain/checkout.py`, `tests/test_checkout.py`
* Nur lesen: `domain/board.py`
* Feature-Dateien: keine

## Work

* [x] Funktion von Rest und verbleibenden Darts (1 bis 3) zu einer Folge von Feldern oder `None`
* [x] Vorschläge selbst berechnen: möglichst wenige Darts, danach bevorzugte Doubles (D20, D16 ...). Keine Tabelle aus fremder Software übernehmen
* [x] Tests zuerst

## Verification

* [x] Jeder Vorschlag für 2 bis 170 ergibt genau den Rest und endet auf Double oder Bull
* [x] Mit 3 Darts gibt es keinen Vorschlag für 159, 162, 163, 165, 166, 168, 169, unter 2 und über 170
* [x] 170 ergibt T20 T20 Bull, 40 ergibt D20, 100 mit 2 Darts T20 D20, 100 mit 1 Dart keinen
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_checkout.py` und Zweitprüfung mit Brute Force. Commit `3fe796c`. API: `suggest_checkout(rest, darts=3) -> tuple[Score, ...] | None`.

**Abweichung:** 121 ergibt T20 T15 D8, nicht T20 T11 D14 wie in der Skizze (dort Beispielwerte). Vor dem bevorzugten Double gilt: keine Stell-Triples unter T10, keine sehr kleinen Stell-Zahlen.
