---
id: 03
status: done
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

* [x] Sprechliste in fester Reihenfolge: 172 Zahlen, dann "Game On", "Game Shot", "Game Shot and the Match", "Du brauchst". Liste und Skript nutzen dieselbe Quelle
* [x] Mit `ffmpeg` an den Pausen schneiden, Stille am Rand entfernen, Lautstärke angleichen, als MP3 ablegen
* [x] Mehrere Aufnahmen nacheinander verarbeiten, jede deckt einen Abschnitt der Liste ab. Einzelne Ansagen ersetzbar machen
* [x] Fehlt `ffmpeg` oder stimmt die Zahl der Stücke nicht: verständliche Meldung, nichts überschreiben
* [x] `docs/ansagen.md`: aufnehmen, schneiden, prüfen, einzelne ersetzen
* [x] Testton im Test künstlich erzeugen, ohne `ffmpeg` den Test überspringen

## Verification

* [x] Eine erzeugte Aufnahme mit bekannten Tönen und Pausen ergibt die richtigen Dateinamen in der richtigen Reihenfolge
* [x] Ein Stück zu viel oder zu wenig bricht mit Soll und Ist ab, vorhandene Dateien bleiben
* [x] Die Liste enthält 0 bis 180 ohne 163, 166, 169, 172, 173, 175, 176, 178, 179
* [x] `data/ansagen/` bleibt außerhalb von Git
* [x] Alle Tests und der Linter laufen fehlerfrei

**Note:** Verifiziert über `tests/test_cut_calls.py`, echten Lauf mit 176 Ansagen und Zweitprüfung. Commits `603c7da 1ebfbad`.

**Abweichung (Wunsch des Nutzers):** KI-Stimme (Kokoro-82M `bm_george`, `tools/speak_calls.py`) statt eigener Aufnahmen, "You require" statt "Du brauchst". Anhören: 4, 6, 8, 80 sind unsicher.
