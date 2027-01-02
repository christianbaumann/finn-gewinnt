---
id: 10
status: open
dependencies:
- 07
---

# Task 10: Aufnahmebilder aus dem Repo nehmen

**Ergebnis:** Das öffentliche Repo enthält im aktuellen Stand nur noch die Testbilder, nicht mehr alle Aufnahmen vom 2027-01-01.

## References

* `design.md#testdaten`
* `data/turns/20270101-*/*.png`. Die `meta.json` mit den Solls bleiben in Git
* Feature-Dateien: keine

## Work

* [ ] Vorher bestätigt der Nutzer die Sicherung am Windows-Rechner außerhalb des Repos (manual testing required)
* [ ] Sicherung am Mac außerhalb des Repos, Anzahl und Prüfsummen vergleichen
* [ ] PNGs nur aus Git nehmen, die Dateien im Haupt-Checkout bleiben
* [ ] Nach dem Merge Bilder in allen betroffenen Checkouts zurücklegen, falls der Pull sie gelöscht hat

## Verification

* [ ] `git ls-files data` nennt nur noch `meta.json`
* [ ] `evaluate` am Mac liefert dasselbe wie vorher
* [ ] `uv run pytest tests/test_real.py` läuft in einem frischen Checkout
* [ ] Die Historie ist unverändert
