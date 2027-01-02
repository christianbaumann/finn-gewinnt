---
id: 04
dependencies:
- 01
- 02
- 03
---

# Task 04: Doppelwürfe im Akkubetrieb prüfen

**Ergebnis:** Am Windows-Rechner ist belegt, ob der eigene Thread Doppelwürfe verhindert und ob die Rechenzeit ihre Ursache war.

## References

* `design.md#abnahme`, `design.md#reihenfolge`
* Voraussetzung: PR 1 aus [`2027-01-01-faster-detection`](../../2027-01-01-faster-detection/design.md) ist auf `main`
* `pyproject.toml` (Version), `uv.lock`, `.github/workflows/installer.yml`
* `docs/genauigkeit.md`: neuer Abschnitt
* Feature-Dateien: keine

## Work

* [ ] Version erhöhen und neuen Installer bauen. Das Release veröffentlicht der Nutzer
* [ ] Anleitung für den Nutzer: neuen Stand installieren, 30 Würfe im üblichen Tempo im Akkubetrieb, alle Aufnahmen bestätigen
* [ ] `timing` auswerten, Ergebnis in `genauigkeit.md`

## Verification

* [ ] Aufnahmen nennen die neue Version mit `installed: true`
* [ ] Kein Doppelwurf in 30 Würfen (manual testing required)
* [ ] Median und größter Wert je Zeit als Notiz, dazu die Aussage zur Ursache
* [ ] Gibt es doch Doppelwürfe, steht die Ursache nach `timing` als Notiz, der Nutzer entscheidet
