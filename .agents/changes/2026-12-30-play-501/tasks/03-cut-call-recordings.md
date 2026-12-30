---
id: 03
status: todo
dependencies: []
---

# Task 03: Aufnahmen für Ansagen schneiden

**Ergebnis:** Aus wenigen langen Sprachaufnahmen entstehen alle benannten Ansage-Dateien, eine Sprechliste gibt die Reihenfolge vor.

## References

* `design.md#ansagen`
* `design.md#eigene-ansagen-im-repo`
* Neu: `tools/cut_calls.py`, `docs/ansagen.md`, `tests/test_cut_calls.py`
* Vorbild für Tests an Skripten: `tests/test_record.py`
* Feature-Dateien: keine

## Work

* [ ] Sprechliste in fester Reihenfolge: 172 Zahlen, dann "Game On", "Game Shot", "Game Shot and the Match", "Du brauchst". Liste und Skript nutzen dieselbe Quelle
* [ ] Mit `ffmpeg` an den Pausen schneiden, Stille am Rand entfernen, Lautstärke angleichen, als MP3 ablegen
* [ ] Mehrere Aufnahmen nacheinander verarbeiten, jede deckt einen Abschnitt der Liste ab. Einzelne Ansagen ersetzbar machen
* [ ] Fehlt `ffmpeg` oder stimmt die Zahl der Stücke nicht: verständliche Meldung, nichts überschreiben
* [ ] `docs/ansagen.md`: aufnehmen, schneiden, prüfen, einzelne ersetzen
* [ ] Testton im Test künstlich erzeugen, ohne `ffmpeg` den Test überspringen

## Verification

* [ ] Eine erzeugte Aufnahme mit bekannten Tönen und Pausen ergibt die richtigen Dateinamen in der richtigen Reihenfolge
* [ ] Ein Stück zu viel oder zu wenig bricht mit Soll und Ist ab, vorhandene Dateien bleiben
* [ ] Die Liste enthält 0 bis 180 ohne 163, 166, 169, 172, 173, 175, 176, 178, 179
* [ ] `data/ansagen/` bleibt außerhalb von Git
* [ ] Alle Tests und der Linter laufen fehlerfrei
