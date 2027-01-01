---
id: 02
status: done
dependencies: []
---

# Task 02: Kameras gleichzeitig auswerten

**Ergebnis:** Die Dartachsen aller Kameras entstehen parallel, der Treffer steht früher fest und ist derselbe.

## References

* PR 1, Feature-Branch `2027-01-01-faster-detection`
* `design.md#pr-1-rechenzeit-und-abfrage`
* `design.md#opencv-und-threads`
* `src/finn_gewinnt/vision/scene.py` (`recognize`)
* `tests/test_scene.py`
* `CLAUDE.md`
* Nur lesen: `cli.py` (`detect`), `accuracy.py`, `tools/record.py` rufen `recognize` ebenfalls
* Daten: `data/turns*` im Haupt-Checkout
* Feature-Dateien: keine

## Work

* [x] Test zuerst: Reihenfolge in `Recognition.axes` folgt `changed`, auch wenn die erste Kamera zuletzt fertig wird
* [x] `find_dart_axis` je Kamera in einem Thread, in beiden Durchgängen (`DIFF_THRESHOLD`, `RETRY_DIFF_THRESHOLD`)
* [x] Fehler aus einem Thread kommen beim Aufrufer an, Test dazu
* [x] Ablauf in `CLAUDE.md` ergänzen

## Verification

* [x] Alle 347 echten Darts: `Recognition` gleich wie mit dem alten Code
  * **Note:** alle Darts mit Bildern aus `turns`, `turns-check`, `turns-check2`, je mit und ohne leere Scheibe, von zwei Agenten getrennt verglichen: keine Abweichung
* [x] Median von `recognize` am Mac sinkt, vorher und nachher abwechselnd gemessen
  * **Note:** 70 Darts aus `turns-check`, 3 Läufe abwechselnd: 169,7 auf 77,7 ms, noch ohne Task 01
* [x] Nach vielen Aufrufen wächst die Zahl der Threads nicht, das Programm beendet sich sauber
  * **Note:** nach 350 Aufrufen gleich viele Threads, Programmende mit Code 0, auch während eine Suche läuft
* [x] `test_scene.py`, `test_real.py`, `test_recorded.py`, `test_session.py` grün
  * **Note:** Mac und [Windows](https://github.com/christianbaumann/finn-gewinnt/actions/runs/53131274739)
* [x] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
  * **Note:** 197 Tests am Mac, Ruff ohne Fehler
