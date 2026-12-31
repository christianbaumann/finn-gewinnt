---
id: 02
dependencies:
- 01
---

# Task 02: Gelöschte Bilder aus dem Verlauf entfernen

**Ergebnis:** Ein frischer Klon ist rund 40 MB kleiner, der Dateistand von `main` und des Release-Tags bleibt bis auf die gelöschten Bilder gleich.

## References

* `design.md#git-verlauf`
* `design.md#verlauf-umschreiben`
* `design.md#reihenfolge`
* `.github/workflows/installer.yml`: startet bei Tag-Push
* Betroffen: `main`, Tag `v0.1.0`. Keine Quelldateien
* Feature-Dateien: keine

## Work

* [ ] Sauberer Arbeitsstand, `main` enthält alles von `origin/main`. Keine weiteren Branches und Worktrees
* [ ] Mirror-Klon von GitHub und Kopie des lokalen Repos als Sicherung außerhalb des Repos, Pfad notieren
* [ ] In einem eigenen frischen Klon des lokalen `main` samt Tag mit `git filter-repo` die Blobs entfernen, die nur in `corrected/` lagen und nicht mehr in `main` sind
* [ ] Prüfungen unten durchführen, Ergebnis dem Nutzer zeigen und **auf Freigabe für den Force-Push warten**
* [ ] Workflow `installer.yml` abschalten, `main` (`--force-with-lease`) und `v0.1.0` pushen, Workflow wieder einschalten
* [ ] Lokales Repo auf den neuen Stand bringen, `data/` und andere nicht versionierte Dateien bleiben
* [ ] Die alten Hashes `1e63783` und `34b49bf` in `design.md` durch die neuen ersetzen (`commit-map` von `git filter-repo`)
* [ ] Nutzer erinnern: Windows-Klon neu anlegen

## Verification

* [ ] Tree-Hash von `main` vor und nach der Bereinigung gleich
* [ ] Genau die 36 Bildinhalte fehlen im neuen Verlauf, alle Bilder in `real-*` sind lesbar
* [ ] `v0.1.0` unterscheidet sich vom alten Tag nur unter `tests/fixtures/corrected/`
* [ ] Commits vor `1e63783` behalten ihre Hashes
* [ ] Nach dem Push: frischer Klon von GitHub etwa 108 statt 148 MB, `git fsck` ohne Fehler
* [ ] Release `v0.1.0` samt `finn-gewinnt-setup.exe` weiter abrufbar, `installer.yml` wieder aktiv und nicht gelaufen
