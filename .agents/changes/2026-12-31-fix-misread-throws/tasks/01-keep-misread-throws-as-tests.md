---
id: 01
dependencies: []
---

# Task 01: Fehlwürfe als Regressionstests

**Ergebnis:** Die 8 falsch gelesenen Würfe laufen als Regressionstests mit, noch als erwartete Fehler. Die übrigen Bilder und JSONs sind gelöscht.

## References

* `design.md#ausgangslage`: Tabelle der 8 Würfe
* `design.md#testdaten`
* `design.md#soll`
* Neu: `tests/test_real.py`, `tests/fixtures/real-*/`
* Entfällt: `tests/fixtures/corrected/`
* Vorbild: `tests/test_synthetic.py`; Format: `load_turn` in `src/finn_gewinnt/storage.py`
* `CLAUDE.md`: Hinweise zu den Testdaten
* Feature-Dateien: keine

## Work

Direkt auf `main`, **nicht pushen** (siehe Task 02).

* [ ] Je Fehlwurf einen Ordner anlegen, Bilder mit `git mv` unverändert übernehmen und in `before`, `after`, `empty` umbenennen:
  - `real-tip-1` bis `-4`: Nr. 1, 4, 5, 8
  - `real-beside-stuck-1` bis `-3`: Nr. 2, 3, 7
  - `real-moved-only-1`: Nr. 6
* [ ] `meta.json` je Ordner: Kalibrierung und nur dieser Dart, bei Nr. 6 `"confirmed": null`
* [ ] `tests/test_real.py`: erkanntes Feld gegen das bestätigte, bei Nr. 6 kein Treffer. `xfail(strict=True)` je Ordner mit Ursache, nach den drei Gruppen geordnet
* [ ] Rest von `corrected/` löschen

## Verification

* [ ] 8 Tests, alle `xfail`, mit denselben Ergebnissen wie in der Tabelle im Design (Nr. 6: 7)
* [ ] SHA-256 aller übernommenen Bilder gleich wie in `corrected/`. 72 Bilder in 8 Ordnern aus 69 Quelldateien (`empty1` von Nr. 1 und 2 doppelt)
* [ ] `corrected/` existiert nicht mehr, nichts verweist darauf
* [ ] `uv run ruff check` und `uv run ruff format --check` ohne Befund
