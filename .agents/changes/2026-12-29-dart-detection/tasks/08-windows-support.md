---
id: 08
dependencies:
- 05
- 06
---

# Task 08: Windows

Die Software läuft auf einem Windows-Rechner mit den 3 Kameras genauso wie auf dem Mac. Der Task wird auf dem Windows-Rechner mit angeschlossenen Kameras umgesetzt.

## References

* `design.md#start-per-befehl`
* `design.md#risiken`

## Befunde

Am Mac aus dem Code gelesen, auf Windows noch nicht geprüft:

* `_backend()` liefert auf Windows `CAP_ANY`. `cv2_enumerate_cameras` listet dann MSMF und DSHOW, jede Kamera erscheint doppelt, und `select_cameras` bricht mit "6 USB-Kameras gefunden, 3 erwartet" ab. Es braucht eine feste Schnittstelle, für Auflisten und Öffnen dieselbe
* `open_capture()` setzt kein Bildformat. Am Mac liefern die Kameras unkomprimiert (`yuvs`) nur 10 fps, auf Windows hilft vermutlich MJPG
* `cv2.imwrite` und `cv2.imread` scheitern auf Windows vermutlich an Umlauten im Pfad, z. B. `C:\Users\Jürgen`. Betrifft `storage.py`, `cameras/replay.py`, `cli.py`
* `ACCESS_HINT` und `README.md` nennen nur die Kamerafreigabe von macOS

## Work

* [ ] Kamerazugriff in `cameras/live.py` unter Windows prüfen: MSMF und DSHOW, jeweils mit und ohne MJPG, mit `measure` vergleichen und danach die Schnittstelle wählen
* [ ] Unterschiede bei Pfaden, Kameraliste und Zugriffsrechten beheben
* [ ] Hinweis zur Kamerafreigabe je Betriebssystem
* [ ] Einrichtung und Start für Windows in `README.md` beschreiben

## Verification

* [ ] Alle automatischen Tests laufen auf Windows
* [ ] `finn-gewinnt cameras` zeigt jede Kamera genau einmal
* [ ] Speichern und Laden funktionieren in einem Ordner mit Umlaut
* [ ] Die Messung aus Task 01 zeigt auf Windows mindestens 25 fps für alle 3 Kameras
* [ ] Kalibrieren, 5 Aufnahmen, Korrektur und Neustart funktionieren von Hand
* [ ] Dieselben gespeicherten Würfe ergeben auf Mac und Windows dieselben Felder (`data/` liegt nicht in Git: `data/turns` kopieren oder `tests/fixtures/` nehmen)
* [ ] Die Funktionen auf dem Mac sind unverändert (am Mac auf dem Task-Branch prüfen)
* [ ] Alle Tests und der Linter laufen fehlerfrei
