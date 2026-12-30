---
id: 09
status: blocked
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

* [x] **Nutzer:** Aufnahmen nach der Sprechliste sprechen und in `data/ansagen/` ablegen
* [x] Schneiden, Vollständigkeit prüfen, stichprobenweise anhören
* [x] **Nutzer entscheidet vor dem Commit der MP3-Dateien:** Das Repo ist öffentlich, die Stimme bleibt in der Historie. Ohne Zustimmung nicht committen
* [ ] **Nutzer:** ein Leg zu viert an der Scheibe spielen
* [ ] Gefundene Fehler mit Test beheben, Rest in `backlog.md`
* [x] README (Spielen, Bild), Bedienung und `CLAUDE.md` (Aufbau, Hinweise) angleichen. Backlog-Punkte streichen, die "Rückgängig" erledigt

## Verification

* [x] Alle 176 Dateien sind vorhanden und richtig benannt
* [ ] Das Leg lief ohne Bedienung am Rechner, außer beim Korrigieren und Rückgängig
* [ ] Spielstand aus Wurfentfernung lesbar, Ansagen verständlich
* [x] Der Name der Referenz-App kommt in Dateien und Commits nicht vor
* [x] Vom Nutzer nicht geprüfte Punkte stehen als offen da, nicht als erledigt
* [x] Alle Tests und der Linter laufen fehlerfrei

**Blockiert (wartet auf den Nutzer):** ein Leg zu viert an der Scheibe (Lesbarkeit, Verständlichkeit).

**Note:** Erledigt ohne Nutzer: 176 MP3s vorhanden und richtig benannt (`data/ansagen/mp3/`), Doku angeglichen, Name der Referenz-App kommt nicht vor, Zweitprüfung mit Ende-zu-Ende-Lauf. Aufnahmen sind KI-Stimme, das Einsprechen entfällt. Backlog-Punkte bleiben, "Rückgängig" löst sie nur im Spiel.

Nutzer (2026-12-30): 4, 6, 8, 80 sind ok, MP3s dürfen ins öffentliche Repo. Commit `8177fc6`.
