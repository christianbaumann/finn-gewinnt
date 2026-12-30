---
id: 09
status: todo
dependencies:
- 03
- 05
- 06
- 07
- 08
---

# Task 09: Eigene Ansagen und Abnahme an der Scheibe

**Ergebnis:** Ein Leg zu viert ist an der echten Scheibe mit eigenen Ansagen gespielt, die Anleitung passt dazu.

## References

* `design.md#prüfung`
* `design.md#ansagen`
* `docs/ansagen.md`, `docs/bedienung.md`, `README.md`, `CLAUDE.md`, `backlog.md`
* `src/finn_gewinnt/web/static/ansagen/`
* Feature-Dateien: keine

## Work

* [ ] **Nutzer:** Aufnahmen nach der Sprechliste sprechen und in `data/ansagen/` ablegen
* [ ] Schneiden, Vollständigkeit prüfen, stichprobenweise anhören
* [ ] **Nutzer entscheidet vor dem Commit der MP3-Dateien:** Das Repo ist öffentlich, die Stimme bleibt in der Historie. Ohne Zustimmung nicht committen
* [ ] **Nutzer:** ein Leg zu viert an der Scheibe spielen
* [ ] Gefundene Fehler mit Test beheben, Rest in `backlog.md`
* [ ] README (Spielen, Bild), Bedienung und `CLAUDE.md` (Aufbau, Hinweise) angleichen. Backlog-Punkte streichen, die "Rückgängig" erledigt

## Verification

* [ ] Alle 176 Dateien sind vorhanden und richtig benannt
* [ ] Das Leg lief ohne Bedienung am Rechner, außer beim Korrigieren und Rückgängig
* [ ] Spielstand aus Wurfentfernung lesbar, Ansagen verständlich
* [ ] Der Name der Referenz-App kommt in Dateien und Commits nicht vor
* [ ] Vom Nutzer nicht geprüfte Punkte stehen als offen da, nicht als erledigt
* [ ] Alle Tests und der Linter laufen fehlerfrei
