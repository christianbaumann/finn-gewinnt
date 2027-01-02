---
id: 07
status: done
dependencies: []
---

# Task 07: Soll je Ereignis festhalten

**Ergebnis:** `evaluate` wertet Doppelwürfe und verschobene Korrekturen richtig. Typische Fehlwürfe vom 2027-01-01 sind als Testfälle gesichert.

## References

* `design.md#testdaten`, `design.md#würfe-vom-2027-01-01`
* `src/finn_gewinnt/accuracy.py` (`Throw`, `evaluate`), `src/finn_gewinnt/storage.py` (`SavedDart`, `load_turn`)
* `tests/test_accuracy.py`, `test_storage.py`, `test_real.py`, neu `tests/fixtures/real-*`
* `data/turns/20270101-*/meta.json`
* Nur lesen: `prototype/two_darts.py` (Soll-Liste `T`)
* `docs/genauigkeit.md` (Zählweise), `CLAUDE.md` (Fixtures)
* Feature-Dateien: keine

## Work

* [x] `expected` je Ereignis in `meta.json`: Liste von Feldern, auch leer. Fehlt sie, gilt `confirmed`
* [x] `evaluate` zählt je Soll-Feld einen Wurf, zusätzliche Treffer getrennt als erfunden. Von Hand ergänzte Darts zählen nicht doppelt
* [x] `evaluate` trennt Würfe mit 2 und 3 auswertbaren Kameras
* [x] Solls der 45 Aufnahmen eintragen. Strittige legt der Nutzer fest: `180129-026`, `180304-029`, `182944-037` (manual testing required)
  * **Note:** vom Nutzer bestätigt: `180129-026` Ereignis 2 `5` und `5`, `180304-029` Ereignis 1 `20`, `182944-037` Ereignis 2 `0` und `0`
* [x] Etwa 8 Testfälle, darunter 3 Doppelwürfe. Noch nicht lösbare als `xfail(strict=True)` mit Ursache
  * **Note:** 8 Fälle, zusammen etwa 45 MB, alle noch `xfail`

## Verification

* [x] Beispiele für Doppelwurf, leeres Soll und erfundenen Dart werden richtig gezählt
  * **Note:** `test_double_throw_counts_each_expected_field_once`, `test_hit_without_expected_field_is_invented`, von Hand nachgerechnet
* [x] `evaluate` an den alten Würfen unverändert: 190/191, 69/70, 86/86
  * **Note:** auch die Fehlerlisten sind gleich
* [x] `evaluate` an den neuen stimmt mit `prototype/two_darts.py` überein, Abweichungen durch geänderte Solls als Notiz
  * **Note:** 75/117: einzeln 67/84 wie im Prototyp, in Doppelwürfen 8/32 statt 8/30 (`182944-037` Ereignis 2 ließ der Prototyp aus), dazu 1 ergänzter Dart ohne Bilder. Mit 2 Kameras 37/82 falsch, mit 3 Kameras 4/34. Erfunden: 1 (`182632-032` Dart 1)
* [x] `test_accuracy.py`, `test_storage.py`, `test_real.py` und Ruff ohne Fehler
  * **Note:** Mac und [Windows-Lauf](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53286697691), Ruff für `src`, `tests`, `tools`
## Notizen

* Im Design nicht geregelt: Ein von Hand ergänzter Dart, der schon im Soll eines Doppelwurfs steht, bekommt `[]`. In unbestätigten Aufnahmen zählen nur Darts mit Soll
* Task 09: `test_real.py` vergleicht nur `hit`, muss dann alle Treffer vergleichen
