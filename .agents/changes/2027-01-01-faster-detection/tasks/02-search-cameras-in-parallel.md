---
id: 02
status: open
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

* [ ] Test zuerst: Reihenfolge in `Recognition.axes` folgt `changed`, auch wenn die erste Kamera zuletzt fertig wird
* [ ] `find_dart_axis` je Kamera in einem Thread, in beiden Durchgängen (`DIFF_THRESHOLD`, `RETRY_DIFF_THRESHOLD`)
* [ ] Fehler aus einem Thread kommen beim Aufrufer an, Test dazu
* [ ] Ablauf in `CLAUDE.md` ergänzen

## Verification

* [ ] Alle 347 echten Darts: `Recognition` gleich wie mit dem alten Code
* [ ] Median von `recognize` am Mac sinkt, vorher und nachher abwechselnd gemessen
* [ ] Nach vielen Aufrufen wächst die Zahl der Threads nicht, das Programm beendet sich sauber
* [ ] `test_scene.py`, `test_real.py`, `test_recorded.py`, `test_session.py` grün
* [ ] Relevante Tests, `uv run ruff check` und `uv run ruff format --check` grün
