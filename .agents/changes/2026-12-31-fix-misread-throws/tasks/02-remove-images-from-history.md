---
id: 02
status: done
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

* [x] Sauberer Arbeitsstand, `main` enthält alles von `origin/main`. Keine weiteren Branches und Worktrees
  **Note:** Parallel bestand lokal `2026-12-31-schwarze-kamera`, mit der Session abgestimmt: keine Pushes, danach `rebase --onto`
* [x] Mirror-Klon von GitHub und Kopie des lokalen Repos als Sicherung außerhalb des Repos, Pfad notieren
  **Note:** `~/git_repos/_own/finn-gewinnt-sicherung-2026-12-31`
* [x] In einem eigenen frischen Klon des lokalen `main` samt Tag mit `git filter-repo` die Blobs entfernen, die nur in `corrected/` lagen und nicht mehr in `main` sind
  **Note:** Entfernt sind 43 Blobs: 36 Bilder und 7 `meta.json`
* [x] Prüfungen unten durchführen, Ergebnis dem Nutzer zeigen und **auf Freigabe für den Force-Push warten**
  **Note:** Freigabe durch den Nutzer am 2026-12-31
* [x] Workflow `installer.yml` abschalten, `main` (`--force-with-lease`) und `v0.1.0` pushen, Workflow wieder einschalten
* [x] Lokales Repo auf den neuen Stand bringen, `data/` und andere nicht versionierte Dateien bleiben
  **Note:** `git reset --keep`, Freigabe durch den Nutzer
* [x] Die alten Hashes `1e63783` und `34b49bf` in `design.md` durch die neuen ersetzen (`commit-map` von `git filter-repo`)
* [x] Nutzer erinnern: Windows-Klon neu anlegen

## Verification

* [x] Tree-Hash von `main` vor und nach der Bereinigung gleich
* [x] Genau die 36 Bildinhalte fehlen im neuen Verlauf, alle Bilder in `real-*` sind lesbar
  **Note:** dazu die 7 alten `meta.json`
* [x] `v0.1.0` unterscheidet sich vom alten Tag nur unter `tests/fixtures/corrected/`
* [x] Commits vor `1e63783` behalten ihre Hashes
* [x] Nach dem Push: frischer Klon von GitHub etwa 108 statt 148 MB, `git fsck` ohne Fehler
  **Note:** 118 MB (113 MiB) statt 156 MB (148 MiB) gepackt, `git fsck` ohne Fehler
* [x] Release `v0.1.0` samt `finn-gewinnt-setup.exe` weiter abrufbar, `installer.yml` wieder aktiv und nicht gelaufen
  **Note:** Download antwortet mit 200, kein neuer Lauf
