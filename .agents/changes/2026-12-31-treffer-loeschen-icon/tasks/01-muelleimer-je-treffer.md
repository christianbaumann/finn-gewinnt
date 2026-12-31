---
id: 01
dependencies: []
---

# Task 01: Treffer per Mülleimer in der Zeile löschen

Jeder erfasste Dart lässt sich mit einem Klick in seiner Tabellenzeile löschen. Der Button "Treffer löschen" entfällt.

## References

* `design.md#umfang`
* `design.md#verhalten`
* `design.md#key-decisions`
* `src/finn_gewinnt/web/static/live.js` (`showDarts`, `hint`, `change`, Handler von `#next`)
* `.claude/rules/delivery-workflow.md`

## Work

* [x] `tests/test_browser.py`: `test_live_page_shows_darts_and_lost_connection` auf das Icon umstellen, Auswahl über `#darts tr.selected` statt `#remove` prüfen; Test schlägt zuerst fehl
* [x] `live.js`, `showDarts`: je erfasstem Dart ein Knopf mit Mülleimer (Inline-SVG) in eigener Zelle, leere Zeilen mit leerer Zelle; die Farbklasse bleibt auf der Zelle "Sicherheit"
* [x] `live.js`: `#remove` samt Handler entfernen, Texte in `hint` anpassen
* [x] `live.html`: leere Kopfzelle, Stil für den Knopf (die allgemeine `button`-Regel passt nicht in die Zeile), Button `#remove` entfernen
* [x] `docs/bedienung.md`: beide Stellen mit "Treffer löschen" auf das Icon umstellen

## Verification

* [x] Nur erfasste Darts haben ein Icon, mit Tooltip und `aria-label` "Treffer #n löschen"
  **Note:** Browsertest (Anzahl Knöpfe, Name über aria-label); title gleich aria-label im Code
* [x] Ein Klick auf das Icon löscht genau diesen Dart ohne Rückfrage, keine Zeile ist danach ausgewählt
  **Note:** Browsertest
* [x] Ein Doppelklick auf das Icon von #2 bei drei Darts lässt zwei übrig
  **Note:** Browsertest
* [x] Ein Klick auf die Zeile wählt sie weiterhin zum Korrigieren
  **Note:** Browsertest
* [x] Einen Button "Treffer löschen" gibt es nicht mehr
  **Note:** grep nach #remove und dem Buttontext, Screenshot
* [x] `uv run pytest tests/test_browser.py`, `uv run ruff check`, `uv run ruff format --check` laufen durch
  **Note:** nur die drei Browsertests mit Dart-Tabelle statt der ganzen Datei (Wunsch des Nutzers), Haupttest 6x in Folge; ruff sauber; kein Windows-Lauf
* [x] Screenshot der Tabelle: Icon passt in die Zeile, Zeilenhöhe bleibt
  **Note:** Playwright-Screenshot, alle Zeilen 38,19 px
